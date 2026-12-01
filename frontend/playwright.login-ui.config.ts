import { defineConfig, devices } from '@playwright/test';
import { getE2EEnvironment } from './e2e/support/e2e-environment';

const configuredEnvironment = 'isolated' as const;

if (
  process.env.FORGE_E2E_ENV &&
  process.env.FORGE_E2E_ENV !== configuredEnvironment
) {
  throw new Error(
    `Playwright isolated config cannot run with FORGE_E2E_ENV="${process.env.FORGE_E2E_ENV}".`,
  );
}

process.env.FORGE_E2E_ENV = configuredEnvironment;
const environment = getE2EEnvironment(configuredEnvironment);

export default defineConfig({
  testDir: './e2e/login',
  testMatch: ['login.spec.ts', 'login-verification.spec.ts'],
  fullyParallel: false,
  workers: 1,
  timeout: 60_000,
  expect: {
    timeout: 15_000,
  },
  reporter: [['list']],
  outputDir: 'test-results/login-ui',
  use: {
    baseURL: environment.frontendBaseURL,
    ...devices['Desktop Chrome'],
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
});
