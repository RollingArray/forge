import { defineConfig, devices } from '@playwright/test';
import { getE2EEnvironment } from './e2e/support/e2e-environment';
import path from 'node:path';

const configuredEnvironment = 'development' as const;

if (
  process.env.FORGE_E2E_ENV &&
  process.env.FORGE_E2E_ENV !== configuredEnvironment
) {
  throw new Error(
    `Playwright development config cannot run with FORGE_E2E_ENV="${process.env.FORGE_E2E_ENV}".`,
  );
}

process.env.FORGE_E2E_ENV = configuredEnvironment;

const environment = getE2EEnvironment(configuredEnvironment);

const isGenerationLifecycleSpecRun = process.argv.some((argument) =>
  argument.includes('model-studio-generation-lifecycle.spec.ts'),
);
if (isGenerationLifecycleSpecRun) {
  const backendSupervisorRuntimeRoot = path.resolve(
    process.cwd(),
    'test-results',
    'backend-supervisor',
  );
  process.env.FORGE_E2E_GENERATION_GATE_DIR = path.join(
    backendSupervisorRuntimeRoot,
    'gates',
  );
  process.env.FORGE_E2E_BACKEND_RESTART_DIR = path.join(
    backendSupervisorRuntimeRoot,
    'control',
  );
}


// Visual slowdown is enabled only for explicitly headed test runs.
const isHeadedRun = process.argv.includes('--headed');
const slowMoMs = isHeadedRun
  ? Math.max(0, Number(process.env.FORGE_E2E_SLOW_MO_MS ?? 0) || 0)
  : 0;

export default defineConfig({

  ...(isGenerationLifecycleSpecRun
    ? {
        webServer: {
          command: 'node ./e2e/support/backend-supervisor.cjs',
          url: 'http://127.0.0.1:18877/ready',
          timeout: 120_000,
          reuseExistingServer: false,
          gracefulShutdown: {
            signal: 'SIGTERM' as const,
            timeout: 120_000,
          },
          stdout: 'pipe' as const,
          stderr: 'pipe' as const,
        },
      }
    : {}),

  testDir: './e2e',
  fullyParallel: false,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  workers: 1,

  reporter: [
    ['list'],
    ['html', { outputFolder: 'playwright-report', open: 'never' }],
  ],

  timeout: 180_000,

  expect: {
    timeout: 15_000,
  },

  use: {
    baseURL: environment.frontendBaseURL,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },

  projects: [
    {
      name: 'local-auth',
      testMatch: '**/local-auth.setup.ts',
      testIgnore: '**/isolated/**',
    },
    {
      name: 'multi-user',
      testMatch: '**/multi-user/**/*.spec.ts',
      use: {
        ...devices['Desktop Chrome'],
      },
    },
    {
      name: 'chromium',
      testIgnore: [
        '**/*.setup.ts',
        '**/isolated/**',
        '**/multi-user/**',
        '**/real-email/**',
        '**/*demo*.spec.ts',
      ],
      dependencies: ['local-auth'],
      use: {
        ...devices['Desktop Chrome'],
        storageState: environment.authStatePath,
        ...(slowMoMs > 0
          ? { launchOptions: { slowMo: slowMoMs } }
          : {}),
      },
    },
  ],
});
