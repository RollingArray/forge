import { test, expect } from '@playwright/test';
import path from 'node:path';
import { getE2EEnvironment } from '../support/e2e-environment';
import { mkdir, readFile, writeFile } from 'node:fs/promises';

const environment = getE2EEnvironment('isolated');
const baseURL = environment.frontendBaseURL;
const sessionsFile = environment.sessionsFilePath;
const authFile = environment.authStatePath;

test('authenticate as isolated FORGE E2E Owner', async () => {
  const sessions = JSON.parse(await readFile(sessionsFile, 'utf8'));
  const session = sessions.owner;

  expect(session).toMatchObject({
    tokenType: 'Bearer',
    user: {
      email: 'forge.owner@collins.com',
      displayName: 'FORGE E2E Owner',
    },
  });
  expect(session.accessToken.length).toBeGreaterThan(0);
  expect(session.user.userId.length).toBeGreaterThan(0);

  const storageState = {
    cookies: [],
    origins: [{
      origin: new URL(baseURL).origin,
      localStorage: [{
        name: 'forge.auth.session',
        value: JSON.stringify(session),
      }],
    }],
  };

  await mkdir(path.dirname(authFile), { recursive: true });
  await writeFile(authFile, JSON.stringify(storageState, null, 2), {
    mode: 0o600,
  });

  console.log('PASS: Isolated FORGE Owner session loaded.');
  console.log('PASS: Isolated Playwright storage state saved.');
});
