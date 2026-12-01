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
  testDir: './e2e',

  fullyParallel: false,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  workers: 1,

  reporter: [
    ['list'],
    ['html', {
      outputFolder: 'playwright-report/workspace-archived',
      open: 'never',
    }],
  ],

  outputDir: 'test-results/workspace-archived-e2e',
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
      name: 'archived-owner-setup',
      testMatch: '**/isolated/auth.setup.ts',
    },
    {
      name: 'workspace-archived-owner',
      testMatch: '**/workspace/**/*.spec.ts',
      dependencies: ['archived-owner-setup'],
      use: {
        ...devices['Desktop Chrome'],
        storageState: environment.authStatePath,
      },
    },
  ],
});
