'use strict';

const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { spawn, execFileSync } = require('node:child_process');
const http = require('node:http');

const ROOT = path.resolve(__dirname, '../../..');
const PYTHON = path.join(ROOT, '.venv/bin/python');
const ENV_FILE = path.join(ROOT, '.env');
const API_URL = 'http://127.0.0.1:8000/health';
const API_PORT = '8000';

const GATE_DIR = process.env.FORGE_E2E_GENERATION_GATE_DIR;
const RESTART_DIR = process.env.FORGE_E2E_BACKEND_RESTART_DIR;

if (!GATE_DIR || !RESTART_DIR) {
  throw new Error('E2E generation gate and backend restart directories must be configured.');
}
if (!fs.existsSync(PYTHON) || !fs.existsSync(ENV_FILE)) {
  throw new Error('FORGE Python environment or .env file is missing.');
}

fs.mkdirSync(GATE_DIR, { recursive: true });
fs.mkdirSync(RESTART_DIR, { recursive: true });

for (const name of fs.readdirSync(GATE_DIR)) {
  fs.rmSync(path.join(GATE_DIR, name), { recursive: true, force: true });
}
for (const name of fs.readdirSync(RESTART_DIR)) {
  fs.rmSync(path.join(RESTART_DIR, name), { recursive: true, force: true });
}

const runtimeDir = fs.mkdtempSync(
  path.join(os.tmpdir(), 'forge-e2e-backend-'),
);
const logPath = path.join(runtimeDir, 'backend.log');
const logFd = fs.openSync(logPath, 'a');

let originalBackend = null;
let managedBackend = null;
let shuttingDown = false;
let restartHandled = false;
let restartInProgress = false;
let monitorTimer = null;
let readinessServer = null;

function run(command, args) {
  return execFileSync(command, args, {
    cwd: ROOT,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
  }).trim();
}

function processInfo(pid) {
  const output = run('ps', [
    '-ww', '-p', String(pid), '-o', 'ppid=,pgid=,command=',
  ]);
  const match = output.match(/^\s*(\d+)\s+(\d+)\s+(.*)$/);
  if (!match) throw new Error(`Cannot inspect process ${pid}.`);
  return {
    ppid: Number(match[1]),
    pgid: Number(match[2]),
    command: match[3],
  };
}

function processCwd(pid) {
  return run('lsof', ['-a', '-p', String(pid), '-d', 'cwd', '-Fn'])
    .split('\n')
    .find((line) => line.startsWith('n'))?.slice(1);
}

function listenerPids() {
  try {
    const output = run('lsof', [
      '-nP', `-iTCP:${API_PORT}`, '-sTCP:LISTEN', '-t',
    ]);
    return [...new Set(output.split(/\s+/).filter(Boolean).map(Number))];
  } catch {
    return [];
  }
}

function isForgeBackendCommand(command) {
  const args = command.trim().split(/\s+/);
  const valueAfter = (flag) => {
    const index = args.indexOf(flag);
    return index >= 0 ? args[index + 1] : undefined;
  };

  return (
    args[args.indexOf('-m') + 1] === 'uvicorn' &&
    args[args.indexOf('-m') + 2] === 'app.main:app' &&
    path.resolve(ROOT, valueAfter('--app-dir') || '') ===
      path.join(ROOT, 'backend/api') &&
    valueAfter('--host') === '127.0.0.1' &&
    valueAfter('--port') === API_PORT &&
    path.resolve(ROOT, valueAfter('--env-file') || '') === ENV_FILE
  );
}

function identifyExistingBackend() {
  const listeners = listenerPids();
  if (!listeners.length) return null;

  const candidates = listeners
    .map((pid) => ({ pid, info: processInfo(pid) }))
    .filter(({ info }) => isForgeBackendCommand(info.command));

  if (candidates.length !== 1) {
    throw new Error(
      `Port 8000 is occupied, but its FORGE Uvicorn owner could not ` +
      `be identified uniquely. Listener PIDs: ${listeners.join(', ')}`,
    );
  }

  const owner = candidates[0];
  const cwd = processCwd(owner.pid);

  if (cwd !== ROOT || owner.info.pgid !== owner.pid) {
    throw new Error(
      `Refusing to take over PID ${owner.pid}: unexpected working ` +
      `directory or process group. cwd=${cwd}, pgid=${owner.info.pgid}`,
    );
  }

  for (const pid of listeners) {
    const info = processInfo(pid);
    if (info.pgid !== owner.info.pgid) {
      throw new Error(
        `Port 8000 has a listener outside the verified Uvicorn ` +
        `process group: PID ${pid}, PGID ${info.pgid}.`,
      );
    }
  }

  return { pid: owner.pid, pgid: owner.info.pgid };
}

function signalGroup(pgid, signal) {
  try {
    process.kill(-pgid, signal);
  } catch (error) {
    if (error.code !== 'ESRCH') throw error;
  }
}

async function waitForGroupExit(pgid, timeoutMs = 15000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      process.kill(-pgid, 0);
    } catch (error) {
      if (error.code === 'ESRCH') return;
      throw error;
    }
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
  throw new Error(`Process group ${pgid} did not stop.`);
}

function backendArgs(reload) {
  const args = [
    '-m', 'uvicorn', 'app.main:app',
    '--app-dir', path.join(ROOT, 'backend/api'),
    '--host', '127.0.0.1',
    '--port', '8000',
    '--env-file', ENV_FILE,
  ];
  if (reload) args.push('--reload');
  return args;
}

function startBackend(reload, useE2eEnvironment = true) {
  const backendEnv = { ...process.env };

  // Uvicorn loads the authoritative JWT secret from .env.
  // Do not let a shorter inherited shell value override it.
  delete backendEnv.FORGE_JWT_SECRET;

  if (useE2eEnvironment) {
    backendEnv.FORGE_E2E_GENERATION_GATE_DIR = GATE_DIR;
    backendEnv.FORGE_E2E_BACKEND_RESTART_DIR = RESTART_DIR;
  } else {
    delete backendEnv.FORGE_E2E_GENERATION_GATE_DIR;
    delete backendEnv.FORGE_E2E_BACKEND_RESTART_DIR;
  }
  const child = spawn(PYTHON, backendArgs(reload), {
    cwd: ROOT,
    env: backendEnv,
    detached: true,
    stdio: ['ignore', logFd, logFd],
  });

  if (!child.pid) throw new Error('Could not start the FORGE backend.');
  child.forgeReload = reload;
  return child;
}

async function waitForHealthy(child, timeoutMs = 60000) {
  const deadline = Date.now() + timeoutMs;

  while (Date.now() < deadline) {
    if (child.exitCode !== null || child.signalCode !== null) {
      throw new Error(
        `Backend PID ${child.pid} exited during startup. See ${logPath}`,
      );
    }

    try {
      const response = await fetch(API_URL);
      if (response.ok) return;
    } catch {}

    await new Promise((resolve) => setTimeout(resolve, 500));
  }

  throw new Error(`Backend health check timed out. See ${logPath}`);
}

async function waitForChildExit(child, timeoutMs = 15000) {
  const deadline = Date.now() + timeoutMs;

  while (Date.now() < deadline) {
    if (child.exitCode !== null || child.signalCode !== null) return;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }

  throw new Error(`Backend child PID ${child.pid} did not exit.`);
}

async function stopManagedBackend(signal = 'SIGTERM') {
  const child = managedBackend;
  if (!child?.pid) return;

  const pid = child.pid;

  const stop = async (requestedSignal) => {
    if (child.forgeReload) {
      signalGroup(pid, requestedSignal);
      await waitForGroupExit(pid);
      return;
    }

    try {
      child.kill(requestedSignal);
    } catch (error) {
      if (error.code !== 'ESRCH') throw error;
    }

    await waitForChildExit(child);
  };

  try {
    await stop(signal);
  } catch (error) {
    if (signal === 'SIGKILL') {
      throw new Error(
        `Could not terminate managed backend PID ${pid} after SIGKILL.`,
        { cause: error },
      );
    }

    await stop('SIGKILL');
  }

  if (managedBackend?.pid === pid) {
    managedBackend = null;
  }
}

async function startManagedBackend() {
  const child = startBackend(false);
  managedBackend = child;

  try {
    await waitForHealthy(child);
    return child.pid;
  } catch (error) {
    // Retain ownership until the failed backend process has exited.
    if (managedBackend?.pid === child.pid) {
      try {
        await stopManagedBackend('SIGTERM');
      } catch {
        await stopManagedBackend('SIGKILL');
      }
    }
    throw error;
  }
}

async function handleRestart(requestPath, ackPath) {
  const request = JSON.parse(fs.readFileSync(requestPath, 'utf8'));

  if (
    request.expected_status !== 'RUNNING' ||
    typeof request.model_id !== 'string' || !request.model_id ||
    typeof request.job_id !== 'string' || !request.job_id
  ) {
    throw new Error('Invalid backend restart request.');
  }

  fs.rmSync(requestPath, { force: true });
  fs.rmSync(ackPath, { force: true });

  const oldPid = managedBackend.pid;

  console.log(`[E2E Backend] Killing owned backend PID ${oldPid}.`);
  await stopManagedBackend('SIGKILL');

  const newPid = await startManagedBackend();
  if (newPid === oldPid) {
    throw new Error('Replacement backend PID did not change.');
  }

  const payload = {
    status: 'healthy',
    old_pid: oldPid,
    new_pid: newPid,
    model_id: request.model_id,
    job_id: request.job_id,
  };

  const temporaryPath = `${ackPath}.tmp`;
  fs.writeFileSync(temporaryPath, JSON.stringify(payload, null, 2) + '\n');
  fs.renameSync(temporaryPath, ackPath);

  restartHandled = true;
  console.log(`[E2E Backend] Backend restarted: ${oldPid} -> ${newPid}.`);
}

async function cleanup() {
  if (shuttingDown) return;
  shuttingDown = true;
  if (monitorTimer) clearInterval(monitorTimer);

  try {
    await stopManagedBackend('SIGTERM');

    if (originalBackend) {
      console.log('[E2E Backend] Restoring the original development backend.');
      const restored = startBackend(true, false);
      managedBackend = restored;

      try {
        await waitForHealthy(restored);
      } catch (error) {
        // Retain ownership until the complete reload process group exits.
        try {
          await stopManagedBackend('SIGTERM');
        } catch {
          await stopManagedBackend('SIGKILL');
        }
        throw error;
      }

      console.log(`[E2E Backend] Original development backend restored (PID ${restored.pid}).`);
      // It is now the normal development service. Leave it running.
      managedBackend = null;
      originalBackend = null;
    }
  } finally {
    if (readinessServer) {
      await new Promise((resolve) => readinessServer.close(resolve));
      readinessServer = null;
    }
    fs.closeSync(logFd);
  }
}

async function main() {
  originalBackend = identifyExistingBackend();

  if (originalBackend) {
    console.log(
      `[E2E Backend] Verified existing FORGE backend PID ${originalBackend.pid}.`,
    );
    signalGroup(originalBackend.pgid, 'SIGTERM');
    await waitForGroupExit(originalBackend.pgid);
  } else {
    console.log('[E2E Backend] No existing backend on port 8000.');
  }

  await startManagedBackend();
  console.log(`[E2E Backend] Managed backend healthy. Log: ${logPath}`);

  readinessServer = http.createServer((request, response) => {
    if (request.url === '/ready') {
      response.writeHead(200, { 'content-type': 'text/plain' });
      response.end('ready');
      return;
    }
    response.writeHead(404);
    response.end();
  });
  await new Promise((resolve, reject) => {
    readinessServer.once('error', reject);
    readinessServer.listen(18877, '127.0.0.1', resolve);
  });

  const requestPath = path.join(RESTART_DIR, 'restart.request');
  const ackPath = path.join(RESTART_DIR, 'restart.ack');

  monitorTimer = setInterval(async () => {
    // setInterval does not await async callbacks. Prevent another tick
    // from interpreting the intentional restart as an unexpected exit.
    if (shuttingDown || restartInProgress) return;

    try {
      if (fs.existsSync(requestPath)) {
        if (restartHandled) {
          throw new Error('A second controlled backend restart was requested.');
        }
        restartInProgress = true;
        try {
          await handleRestart(requestPath, ackPath);
        } finally {
          restartInProgress = false;
        }
        return;
      }

      if (
        managedBackend &&
        (managedBackend.exitCode !== null || managedBackend.signalCode !== null)
      ) {
        throw new Error(
          `Managed backend exited unexpectedly. See ${logPath}`,
        );
      }
    } catch (error) {
      console.error('[E2E Backend] Supervisor failure:', error);
      process.exitCode = 1;
      await cleanup();
      process.exit(1);
    }
  }, 150);

  monitorTimer.unref();
}

process.on('SIGTERM', async () => {
  try {
    await cleanup();
    process.exit(0);
  } catch (error) {
    console.error('[E2E Backend] Cleanup failed:', error);
    process.exit(1);
  }
});

process.on('SIGINT', async () => {
  try {
    await cleanup();
    process.exit(0);
  } catch (error) {
    console.error('[E2E Backend] Cleanup failed:', error);
    process.exit(1);
  }
});

main().catch(async (error) => {
  console.error('[E2E Backend] Startup failed:', error);
  try {
    await cleanup();
  } catch (cleanupError) {
    console.error('[E2E Backend] Recovery cleanup failed:', cleanupError);
  }
  process.exit(1);
});
