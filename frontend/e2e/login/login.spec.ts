import { test, expect } from '@playwright/test';

const TEST_EMAIL = 'forge.e2e@example.com';

test.describe('LG01 - Login', () => {
  test.use({
    storageState: {
      cookies: [],
      origins: [],
    },
  });

  test.beforeEach(async ({ page }) => {
    await page.goto('/login', { waitUntil: 'networkidle' });
  });

  test('LG01-01: renders login screen and required controls', async ({ page }) => {
    await expect(page).toHaveTitle('FORGE');
    await expect(page.locator('#email')).toBeVisible();
    await expect(page.getByRole('button', { name: /Send sign-in link/ })).toBeVisible();
    await expect(page.getByText(/Technical Data Strictly Prohibited/i)).toBeVisible();

    const metadataResponse = await page.request.get('/forge-build.json');
    const version = page.getByTestId('application-version');

    if (metadataResponse.ok()) {
      const metadata = (await metadataResponse.json()) as {
        application_version: string;
      };

      expect(metadata.application_version).toBeTruthy();
      await expect(version).toHaveText(metadata.application_version);
    } else {
      await expect(version).toHaveText('Development build');
    }
    await expect(version).toHaveClass(/select-text/);
    await expect(version).toHaveClass(/rounded-md/);
    await expect(version).toHaveClass(/border/);

    expect(
      await version.evaluate((element) => element.closest('a') === null),
    ).toBe(true);

    await expect(
      page.getByText('Deployment Identity', { exact: true }),
    ).toBeVisible();

    await expect(
      page.getByText(
        `©${new Date().getFullYear()} Collins Aerospace. All rights reserved.`,
        { exact: true },
      ),
    ).toBeVisible();
    await expect(page.getByText('v0.1.0', { exact: true })).toHaveCount(0);
    await expect(page.getByText('Privacy', { exact: true })).toHaveCount(0);
    await expect(page.getByText('Terms', { exact: true })).toHaveCount(0);
    await expect(page.getByText('Support', { exact: true })).toHaveCount(0);
  });

  test('LG01-02: falls back to Development build when metadata is unavailable', async ({
    page,
  }) => {
    await page.route('**/forge-build.json', (route) =>
      route.fulfill({
        status: 404,
        contentType: 'application/json',
        body: '{}',
      }),
    );

    await page.reload({ waitUntil: 'networkidle' });

    await expect(page.getByTestId('application-version')).toHaveText(
      'Development build',
    );
  });

  test('LG01-03: prevents submission when email is empty', async ({ page }) => {
    await expect(page.getByRole('button', { name: /Send sign-in link/ })).toBeDisabled();
  });

  test('LG01-04: rejects malformed email addresses', async ({ page }) => {
    const email = page.locator('#email');
    const button = page.getByRole('button', { name: /Send sign-in link/ });

    await email.fill('not-an-email');

    const valid = await email.evaluate((el: HTMLInputElement) => el.checkValidity());

    expect(valid).toBe(false);
    await expect(button).toBeDisabled();
  });

  test('LG01-05: enables submission for a valid email address', async ({ page }) => {
    await page.locator('#email').fill(TEST_EMAIL);
    await expect(page.getByRole('button', { name: /Send sign-in link/ })).toBeEnabled();
  });

  test('LG01-06: displays confirmation after successful request', async ({ page }) => {
    let requestCount = 0;

    await page.route('**/api/**', async (route) => {
      requestCount += 1;
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: '{}',
      });
    });

    await page.locator('#email').fill(TEST_EMAIL);
    await page.getByRole('button', { name: /Send sign-in link/ }).click();

    await expect(page.getByText(/Sign-in link sent/i)).toBeVisible();
    await expect(page.getByText(TEST_EMAIL)).toBeVisible();
    expect(requestCount).toBe(1);
  });

  test('LG01-07: displays an error for HTTP 403', async ({ page }) => {
    await page.route('**/api/**', async (route) => {
      await route.fulfill({
        status: 403,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Forbidden' }),
      });
    });

    await page.locator('#email').fill(TEST_EMAIL);
    await page.getByRole('button', { name: /Send sign-in link/ }).click();

    await expect(page.getByRole('alert')).toBeVisible();
  });

  test('LG01-08: displays an error for HTTP 500', async ({ page }) => {
    await page.route('**/api/**', async (route) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Internal server error' }),
      });
    });

    await page.locator('#email').fill(TEST_EMAIL);
    await page.getByRole('button', { name: /Send sign-in link/ }).click();

    await expect(page.getByRole('alert')).toBeVisible();
  });

  test('LG01-09: handles a network failure', async ({ page }) => {
    await page.route('**/api/**', async (route) => {
      await route.abort('failed');
    });

    await page.locator('#email').fill(TEST_EMAIL);
    await page.getByRole('button', { name: /Send sign-in link/ }).click();

    await expect(page.getByRole('alert')).toBeVisible();
  });

  test('LG01-10: allows changing email after successful request', async ({ page }) => {
    await page.route('**/api/**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: '{}',
      });
    });

    await page.locator('#email').fill(TEST_EMAIL);
    await page.getByRole('button', { name: /Send sign-in link/ }).click();

    await expect(page.getByText(/Sign-in link sent/i)).toBeVisible();

    await page.getByRole('button', { name: /Use a different email/i }).click();

    await expect(page.locator('#email')).toBeVisible();
    await expect(page.locator('#email')).toHaveValue(TEST_EMAIL);

    await page.locator('#email').fill('another.user@example.com');
    await expect(
      page.getByRole('button', {
        name: /Send sign-in link/,
      }),
    ).toBeEnabled();
  });

  test('LG01-11: disables controls and prevents duplicate requests while pending', async ({
    page,
  }) => {
    let requestCount = 0;
    let releaseRequest!: () => void;

    const requestGate = new Promise<void>((resolve) => {
      releaseRequest = resolve;
    });

    await page.route('**/auth/magic-link', async (route) => {
      requestCount += 1;
      await requestGate;

      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: '{}',
      });
    });

    const email = page.locator('#email');
    const button = page.locator('button.continue-button').first();

    await email.fill(TEST_EMAIL);
    await button.click();

    await expect.poll(() => requestCount).toBe(1);

    await expect(button).toContainText('Sending link...');
    await expect(button).toBeDisabled();
    await expect(email).toBeDisabled();

    // A second click must not produce another request.
    await button.click({ force: true });
    expect(requestCount).toBe(1);

    releaseRequest();

    await expect(page.getByText(/Sign-in link sent/i)).toBeVisible();
    expect(requestCount).toBe(1);
  });
});
