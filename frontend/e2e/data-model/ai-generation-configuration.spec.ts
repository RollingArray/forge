/**
 * ai-generation-configuration.spec.ts
 * 
 * Author:
 * -------
 * FORGE Project
 * 
 * Purpose:
 * --------
 * Validates AI generation configuration and snapshot behaviour through E2E tests.
 * 
 * Responsibilities:
 * ------------------
 * - Verify configuration retrieval, editing, and persistence.
 * - Test effective configuration snapshots stored with generation jobs.
 * - Verify that resumed jobs retain their original configuration.
 */

import { test, expect } from './model-studio.fixtures';
import { readFileSync } from 'node:fs';
import { access, mkdir, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import type { Browser, BrowserContext, Page } from '@playwright/test';
import { getE2EEnvironment } from '../support/e2e-environment';

const e2eEnvironment = getE2EEnvironment('development');

function loadE2eSessions(): Record<string, any> {
  return JSON.parse(
    readFileSync(e2eEnvironment.sessionsFilePath, 'utf8'),
  ) as Record<string, any>;
}

async function openIdentityPage(
  browser: Browser,
  identity: 'contributor' | 'viewer',
  modelId: string,
): Promise<{ context: BrowserContext; page: Page }> {
  const session = loadE2eSessions()[identity];

  if (!session?.accessToken || !session?.user?.email) {
    throw new Error(`Missing or invalid E2E session for ${identity}`);
  }

  const context = await browser.newContext({
    baseURL: e2eEnvironment.frontendBaseURL,
  });

  await context.addInitScript((storedSession) => {
    window.localStorage.setItem(
      'forge.auth.session',
      JSON.stringify(storedSession),
    );
  }, session);

  const page = await context.newPage();

  await page.goto(
    `/workspace/${modelId}/data-model/generate`,
  );

  return { context, page };
}

async function grantModelAccess(
  ownerPage: Page,
  modelName: string,
  email: string,
  role: 'Contributor' | 'Viewer',
): Promise<void> {
  await ownerPage.goto('/workspace');

  const ownerCard = ownerPage.locator('.dataModel-card').filter({
    has: ownerPage.getByRole('heading', {
      name: modelName,
      exact: true,
    }),
  });

  await expect(ownerCard).toHaveCount(1);

  await ownerCard.getByRole('button', {
    name: 'Share Data Model',
  }).click();

  const shareDialog = ownerPage.getByRole('dialog', {
    name: 'Share Data Model',
  });

  await expect(shareDialog).toBeVisible();

  const search = shareDialog.getByPlaceholder('Search by name or email');
  await search.fill(email);

  const result = shareDialog
    .locator('.user-search-result')
    .filter({ hasText: email });

  await expect(result).toBeVisible();
  await result.click();

  if (role === 'Viewer') {
    await shareDialog.locator('.role-option')
      .filter({ hasText: 'Viewer' })
      .click();
  }

  await shareDialog.getByRole('button', {
    name: `Add ${role}`,
  }).click();

  const accessRecord = shareDialog
    .locator('.access-person')
    .filter({ hasText: email });

  await expect(
    accessRecord.locator('.access-role-option.selected'),
  ).toContainText(role);

  await ownerPage.keyboard.press('Escape');
}

async function openAiConfiguration(page: Page, modelId: string): Promise<void> {
  await page.goto(
    `/workspace/${modelId}/data-model/generate`,
  );

  const configurationButton = page.getByRole('button', {
    name: 'AI Configuration',
    exact: true,
  });

  await expect(configurationButton).toBeVisible();
  await configurationButton.click();

  await expect(
    page.getByRole('dialog', {
      name: 'AI Generation Configuration',
    }),
  ).toBeVisible();
}


async function setSliderValue(
  page: Page,
  selector: string,
  value: number,
): Promise<void> {
  const slider = page.locator(selector);

  await slider.evaluate((element, nextValue) => {
    const input = element as HTMLInputElement;
    input.value = String(nextValue);
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
  }, value);
}

async function expectSliderDisplay(
  page: Page,
  selector: string,
  expected: string,
): Promise<void> {
  const slider = page.locator(selector);
  const value = slider
    .locator('xpath=ancestor::div[contains(@class,"setting-row")]')
    .locator('.slider-value strong');

  await expect(value).toHaveText(expected);
}

async function closeAiConfiguration(page: Page): Promise<void> {
  const dialog = page.getByRole('dialog', {
    name: 'AI Generation Configuration',
  });

  const closeButtons = dialog.getByRole('button', {
    name: 'Close',
    exact: true,
  });

  await expect(closeButtons).toHaveCount(2);
  await closeButtons.last().click();

  await expect(dialog).toHaveCount(0);
}

async function selectThinkingLevel(
  page: Page,
  level: 'Low' | 'Medium' | 'High',
): Promise<void> {
  const card = page.locator('app-choice-card')
    .filter({ hasText: level })
    .locator('button.choice-card');

  await card.click();
  await expect(card).toHaveClass(/selected/);
}

async function expectThinkingLevel(
  page: Page,
  level: 'Low' | 'Medium' | 'High',
): Promise<void> {
  const selectedCards = page.locator(
    'app-choice-card button.choice-card.selected',
  );

  await expect(selectedCards).toHaveCount(1);
  await expect(
    page.locator('app-choice-card')
      .filter({ hasText: level })
      .locator('button.choice-card'),
  ).toHaveClass(/selected/);
}

interface MS32GenerationJob {
  data_model_id: string;
  job_id: string;
  status: string;
  total_target_rows: number;
  total_generated_rows: number;
  progress: number;
}

interface MS32EffectiveAIConfiguration {
  provider: string;
  base_url: string;
  model: string;
  thinking_level: string;
  keep_alive: string;
  capability_timeout_seconds: number;
  generation_timeout_seconds: number;
  temperature: number | null;
  top_p: number | null;
  top_k: number | null;
}

async function prepareSemanticModelForGeneration(
  page: Page,
  modelId: string,
): Promise<void> {
  // The semantic fixture leaves the imported model in Model Studio.
  // Complete validation before proceeding to the Population Plan.
  const continueToValidation = page.getByRole('button', {
    name: 'Continue to Validation',
    exact: true,
  });

  if (await continueToValidation.isVisible().catch(() => false)) {
    await expect(continueToValidation).toBeEnabled({ timeout: 60_000 });
    await continueToValidation.click();
  }

  const continueToPopulation = page.getByRole('button', {
    name: 'Continue to Population',
    exact: true,
  });

  await expect(continueToPopulation).toBeEnabled({ timeout: 60_000 });
  await continueToPopulation.click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/data-model/population$`),
    { timeout: 60_000 },
  );

  await expect(
    page.getByRole('button', {
      name: 'Review & Accept Plan',
      exact: true,
    }),
  ).toBeEnabled({ timeout: 60_000 });

  await page.getByRole('button', {
    name: 'Review & Accept Plan',
    exact: true,
  }).click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/data-model/generate$`),
    { timeout: 60_000 },
  );
}

async function saveMS32Configuration(
  page: Page,
  modelId: string,
  configuration: {
    thinkingLevel: 'Low' | 'Medium' | 'High';
    temperature: number;
    topP: number;
    topK: number;
  },
): Promise<void> {
  await openAiConfiguration(page, modelId);

  await selectThinkingLevel(page, configuration.thinkingLevel);
  await setSliderValue(page, '#temperature', configuration.temperature);
  await setSliderValue(page, '#top-p', configuration.topP);
  await setSliderValue(page, '#top-k', configuration.topK);

  await page.getByRole('button', {
    name: 'Save configuration',
  }).click();

  await expect(page.getByText('Configuration saved')).toBeVisible({
    timeout: 15_000,
  });

  await closeAiConfiguration(page);
}

async function getMS32AuthorizationHeaders(
  page: Page,
): Promise<Record<string, string>> {
  const session = await page.evaluate(() => {
    const stored = localStorage.getItem('forge.auth.session');
    if (!stored) return null;

    try {
      const parsed = JSON.parse(stored);
      return {
        accessToken: parsed.accessToken,
        tokenType: parsed.tokenType,
      };
    } catch {
      return null;
    }
  });

  expect(session?.accessToken).toBeTruthy();
  expect(session?.tokenType).toBe('Bearer');

  return {
    Authorization: `${session!.tokenType} ${session!.accessToken}`,
  };
}

async function createMS32GenerationJob(
  page: Page,
  modelId: string,
): Promise<MS32GenerationJob> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.post(
    `${origin}/api/v1/data-models/${modelId}/generation`,
    {
      headers: await getMS32AuthorizationHeaders(page),
      data: {},
    },
  );

  expect(
    response.status(),
    `Generation job creation failed: ${await response.text()}`,
  ).toBe(201);

  return await response.json() as MS32GenerationJob;
}

async function getMS32GenerationJob(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<MS32GenerationJob> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}`,
    { headers: await getMS32AuthorizationHeaders(page) },
  );

  expect(
    response.status(),
    `Generation job lookup failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as MS32GenerationJob;
}

async function controlMS32GenerationJob(
  page: Page,
  modelId: string,
  jobId: string,
  action: 'start' | 'pause',
): Promise<MS32GenerationJob> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.post(
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}/${action}`,
    {
      headers: await getMS32AuthorizationHeaders(page),
      data: {},
    },
  );

  expect(
    response.status(),
    `Generation ${action} failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as MS32GenerationJob;
}

function readMS32PersistedSnapshot(
  modelId: string,
  jobId: string,
): MS32EffectiveAIConfiguration {
  const repositoryRoot = resolve(process.cwd(), '..');
  const configuredDataModelRoot = process.env.FORGE_E2E_DATA_MODEL_ROOT;

  const dataModelRoot = configuredDataModelRoot
    ? resolve(configuredDataModelRoot)
    : e2eEnvironment.name === 'isolated'
      ? resolve(
          repositoryRoot,
          process.env.FORGE_E2E_RUNTIME_DIR
            ?? 'dist/forge-e2e/forge-e2e-full-suite',
          'forge-deployment',
          'backend',
          'api',
          'data',
          'data_model',
        )
      : resolve(
          repositoryRoot,
          'backend',
          'api',
          'data',
          'data_model',
        );

  const jobPath = resolve(
    dataModelRoot,
    modelId,
    'generation',
    jobId,
    'job.json',
  );

  const persistedJob = JSON.parse(readFileSync(jobPath, 'utf8')) as {
    ai_generation_configuration?: MS32EffectiveAIConfiguration | null;
  };

  expect(
    persistedJob.ai_generation_configuration,
    `Expected an AI configuration snapshot in ${jobPath}`,
  ).toBeTruthy();

  return persistedJob.ai_generation_configuration!;
}

async function waitForMS32GateMarker(marker: string): Promise<void> {
  await expect.poll(
    async () => {
      try {
        await access(marker);
        return true;
      } catch {
        return false;
      }
    },
    { timeout: 480_000, intervals: [100, 250, 500, 1_000] },
  ).toBe(true);
}

async function waitForMS32JobStatus(
  page: Page,
  modelId: string,
  jobId: string,
  expectedStatus: string,
  timeout = 120_000,
): Promise<void> {
  await expect.poll(
    async () => (
      await getMS32GenerationJob(page, modelId, jobId)
    ).status,
    { timeout, intervals: [250, 500, 1000] },
  ).toBe(expectedStatus);
}


test.describe('MS32 - AI Generation Configuration', () => {
  test('MS32-01: semantic model exposes AI Configuration', async ({
    page,
    semanticModelStudio,
  }) => {
    await page.goto(
      `/workspace/${semanticModelStudio.id}/data-model/generate`,
    );

    await expect(
      page.getByRole('button', {
        name: 'AI Configuration',
        exact: true,
      }),
    ).toBeVisible();
  });

  test('MS32-02: deterministic-only model hides AI Configuration', async ({
    page,
    populatedModelStudio,
  }) => {
    await page.goto(
      `/workspace/${populatedModelStudio.id}/data-model/generate`,
    );

    await expect(
      page.getByRole('button', {
        name: 'AI Configuration',
        exact: true,
      }),
    ).toHaveCount(0);
  });


  test('MS32-03: AI Configuration opens for a semantic model', async ({
    page,
    semanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);

    await expect(
      page.getByRole('dialog', {
        name: 'AI Generation Configuration',
      }),
    ).toBeVisible();
  });

  test('MS32-04: provider and model are admin-managed and read-only', async ({
    page,
    semanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);

    const dialog = page.getByRole('dialog', {
      name: 'AI Generation Configuration',
    });

    await expect(dialog.locator('.admin-managed-label')).toContainText(
      'ADMIN MANAGED',
    );

    const providerLabel = dialog.locator('.field-label').filter({
      hasText: 'AI provider',
    });
    const modelLabel = dialog.locator('.field-label').filter({
      hasText: 'Model',
    });

    await expect(providerLabel).toBeVisible();
    await expect(modelLabel).toBeVisible();

    const providerCard = providerLabel.locator('xpath=..');
    const modelCard = modelLabel.locator('xpath=..');

    await expect(
      providerCard.locator('input, select, textarea, button'),
    ).toHaveCount(0);

    await expect(
      modelCard.locator('input, select, textarea, button'),
    ).toHaveCount(0);

    await expect(dialog.locator('#ai-configuration-form')).toBeVisible();
  });

  test('MS32-05: Viewer can inspect AI Configuration but cannot edit it', async ({
    page,
    browser,
    semanticModelStudio,
  }) => {
    const viewerEmail = 'forge.viewer@collins.com';
    let viewerContext: BrowserContext | undefined;

    try {
      await grantModelAccess(
        page,
        semanticModelStudio.name,
        viewerEmail,
        'Viewer',
      );

      const viewer = await openIdentityPage(
        browser,
        'viewer',
        semanticModelStudio.id,
      );

      viewerContext = viewer.context;

      await openAiConfiguration(viewer.page, semanticModelStudio.id);

      const dialog = viewer.page.getByRole('dialog', {
        name: 'AI Generation Configuration',
      });

      await expect(dialog.locator('.read-only-settings')).toBeVisible();
      await expect(dialog.locator('#ai-configuration-form')).toHaveCount(0);

      await expect(
        dialog.getByRole('button', {
          name: 'Save configuration',
        }),
      ).toHaveCount(0);

      await expect(
        dialog.getByRole('button', {
          name: 'Restore system defaults',
        }),
      ).toHaveCount(0);
    } finally {
      await viewerContext?.close();
    }
  });

  test('MS32-06: Owner and Contributor can edit AI Configuration', async ({
    page,
    browser,
    semanticModelStudio,
  }) => {
    let contributorContext: BrowserContext | undefined;

    try {
      // Verify the model owner can edit.
      await openAiConfiguration(page, semanticModelStudio.id);

      const ownerDialog = page.getByRole('dialog', {
        name: 'AI Generation Configuration',
      });

      await expect(ownerDialog.locator('#ai-configuration-form')).toBeVisible();
      await expect(
        ownerDialog.getByRole('button', {
          name: 'Save configuration',
        }),
      ).toBeVisible();

      // Grant Contributor access using the existing workspace sharing flow.
      await grantModelAccess(
        page,
        semanticModelStudio.name,
        'forge.contributor@collins.com',
        'Contributor',
      );

      const contributor = await openIdentityPage(
        browser,
        'contributor',
        semanticModelStudio.id,
      );

      contributorContext = contributor.context;

      await openAiConfiguration(contributor.page, semanticModelStudio.id);

      const contributorDialog = contributor.page.getByRole('dialog', {
        name: 'AI Generation Configuration',
      });

      await expect(
        contributorDialog.locator('#ai-configuration-form'),
      ).toBeVisible();

      await expect(
        contributorDialog.getByRole('button', {
          name: 'Save configuration',
        }),
      ).toBeVisible();
    } finally {
      await contributorContext?.close();
    }
  });


  test('MS32-07: thinking level offers Low, Medium and High choices', async ({
    page,
    semanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);

    const dialog = page.getByRole('dialog', {
      name: 'AI Generation Configuration',
    });

    const low = dialog.locator('app-choice-card').filter({ hasText: 'Low' })
      .locator('button.choice-card');
    const medium = dialog.locator('app-choice-card').filter({ hasText: 'Medium' })
      .locator('button.choice-card');
    const high = dialog.locator('app-choice-card').filter({ hasText: 'High' })
      .locator('button.choice-card');

    await expect(low).toBeVisible();
    await expect(medium).toBeVisible();
    await expect(high).toBeVisible();
    await expect(low).toHaveClass(/selected/);

    await medium.click();
    await expect(medium).toHaveClass(/selected/);
    await expect(low).not.toHaveClass(/selected/);

    await high.click();
    await expect(high).toHaveClass(/selected/);
    await expect(medium).not.toHaveClass(/selected/);
  });

  test('MS32-08: Temperature slider exposes its supported range and provider default', async ({
    page,
    semanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);

    const dialog = page.getByRole('dialog', {
      name: 'AI Generation Configuration',
    });
    const slider = dialog.locator('#temperature');

    await expect(slider).toBeVisible();
    await expect(slider).toHaveAttribute('type', 'range');
    await expect(slider).toHaveAttribute('min', '0');
    await expect(slider).toHaveAttribute('max', '2');
    await expect(slider).toHaveAttribute('step', '0.1');
    await expect(
      slider.locator('xpath=ancestor::div[contains(@class,"setting-row")]')
        .locator('.slider-value strong'),
    ).toHaveText('Provider default');
  });

  test('MS32-09: Top P slider exposes its supported range and provider default', async ({
    page,
    semanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);

    const dialog = page.getByRole('dialog', {
      name: 'AI Generation Configuration',
    });
    const slider = dialog.locator('#top-p');

    await expect(slider).toBeVisible();
    await expect(slider).toHaveAttribute('type', 'range');
    await expect(slider).toHaveAttribute('min', '0');
    await expect(slider).toHaveAttribute('max', '1');
    await expect(slider).toHaveAttribute('step', '0.05');
    await expect(
      slider.locator('xpath=ancestor::div[contains(@class,"setting-row")]')
        .locator('.slider-value strong'),
    ).toHaveText('Provider default');
  });

  test('MS32-10: Top K is optional and exposes its supported range', async ({
    page,
    semanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);

    const dialog = page.getByRole('dialog', {
      name: 'AI Generation Configuration',
    });
    const slider = dialog.locator('#top-k');

    await expect(slider).toBeVisible();
    await expect(slider).toHaveAttribute('type', 'range');
    await expect(slider).toHaveAttribute('min', '1');
    await expect(slider).toHaveAttribute('max', '100');
    await expect(slider).toHaveAttribute('step', '1');
    await expect(
      slider.locator('xpath=ancestor::div[contains(@class,"setting-row")]')
        .locator('.slider-value strong'),
    ).toHaveText('Provider default');
  });



  test('MS32-11: save configuration persists per-model overrides', async ({
    page,
    semanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);

    await selectThinkingLevel(page, 'Medium');
    await setSliderValue(page, '#temperature', 1.2);
    await setSliderValue(page, '#top-p', 0.85);
    await setSliderValue(page, '#top-k', 55);

    await page.getByRole('button', {
      name: 'Save configuration',
    }).click();

    await expect(page.getByText('Configuration saved')).toBeVisible();

    await expectThinkingLevel(page, 'Medium');
    await expectSliderDisplay(page, '#temperature', '1.2');
    await expectSliderDisplay(page, '#top-p', '0.85');
    await expectSliderDisplay(page, '#top-k', '55');
  });

  test('MS32-12: saved configuration remains after closing and reopening', async ({
    page,
    semanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);

    await selectThinkingLevel(page, 'High');
    await setSliderValue(page, '#temperature', 1.5);
    await setSliderValue(page, '#top-p', 0.75);
    await setSliderValue(page, '#top-k', 70);

    await page.getByRole('button', {
      name: 'Save configuration',
    }).click();

    await expect(page.getByText('Configuration saved')).toBeVisible();

    await closeAiConfiguration(page);
    await openAiConfiguration(page, semanticModelStudio.id);

    await expectThinkingLevel(page, 'High');
    await expectSliderDisplay(page, '#temperature', '1.5');
    await expectSliderDisplay(page, '#top-p', '0.75');
    await expectSliderDisplay(page, '#top-k', '70');
  });

  test('MS32-13: restore system defaults removes saved overrides', async ({
    page,
    semanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);

    await selectThinkingLevel(page, 'High');
    await setSliderValue(page, '#temperature', 1.4);
    await setSliderValue(page, '#top-p', 0.8);
    await setSliderValue(page, '#top-k', 65);

    await page.getByRole('button', {
      name: 'Save configuration',
    }).click();

    await expect(page.getByText('Configuration saved')).toBeVisible();

    const resetButton = page.getByRole('button', {
      name: 'Restore system defaults',
    });

    await expect(resetButton).toBeEnabled();
    await resetButton.click();

    await expect(page.getByText('Defaults restored')).toBeVisible();

    await expectThinkingLevel(page, 'Low');
    await expectSliderDisplay(page, '#temperature', 'Provider default');
    await expectSliderDisplay(page, '#top-p', 'Provider default');
    await expectSliderDisplay(page, '#top-k', 'Provider default');

    await closeAiConfiguration(page);
    await openAiConfiguration(page, semanticModelStudio.id);

    await expectThinkingLevel(page, 'Low');
    await expectSliderDisplay(page, '#temperature', 'Provider default');
    await expectSliderDisplay(page, '#top-p', 'Provider default');
    await expectSliderDisplay(page, '#top-k', 'Provider default');
  });

  test('MS32-14: closing without saving discards draft changes', async ({
    page,
    semanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);

    await expectThinkingLevel(page, 'Low');
    await expectSliderDisplay(page, '#temperature', 'Provider default');
    await expectSliderDisplay(page, '#top-p', 'Provider default');
    await expectSliderDisplay(page, '#top-k', 'Provider default');

    await selectThinkingLevel(page, 'High');
    await setSliderValue(page, '#temperature', 1.8);
    await setSliderValue(page, '#top-p', 0.65);
    await setSliderValue(page, '#top-k', 80);

    await closeAiConfiguration(page);
    await openAiConfiguration(page, semanticModelStudio.id);

    await expectThinkingLevel(page, 'Low');
    await expectSliderDisplay(page, '#temperature', 'Provider default');
    await expectSliderDisplay(page, '#top-p', 'Provider default');
    await expectSliderDisplay(page, '#top-k', 'Provider default');
  });


  test('MS32-15: two semantic models retain independent configurations', async ({
    page,
    semanticModelStudio,
    secondSemanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);
    await selectThinkingLevel(page, 'High');
    await setSliderValue(page, '#temperature', 1.5);
    await setSliderValue(page, '#top-p', 0.75);
    await setSliderValue(page, '#top-k', 70);

    await page.getByRole('button', {
      name: 'Save configuration',
    }).click();
    await expect(page.getByText('Configuration saved')).toBeVisible();
    await closeAiConfiguration(page);

    await openAiConfiguration(page, secondSemanticModelStudio.id);
    await expectThinkingLevel(page, 'Low');
    await expectSliderDisplay(page, '#temperature', 'Provider default');
    await expectSliderDisplay(page, '#top-p', 'Provider default');
    await expectSliderDisplay(page, '#top-k', 'Provider default');

    await selectThinkingLevel(page, 'Medium');
    await setSliderValue(page, '#temperature', 0.8);
    await setSliderValue(page, '#top-p', 0.9);
    await setSliderValue(page, '#top-k', 40);

    await page.getByRole('button', {
      name: 'Save configuration',
    }).click();
    await expect(page.getByText('Configuration saved')).toBeVisible();
    await closeAiConfiguration(page);

    await openAiConfiguration(page, semanticModelStudio.id);
    await expectThinkingLevel(page, 'High');
    await expectSliderDisplay(page, '#temperature', '1.5');
    await expectSliderDisplay(page, '#top-p', '0.75');
    await expectSliderDisplay(page, '#top-k', '70');
    await closeAiConfiguration(page);

    await openAiConfiguration(page, secondSemanticModelStudio.id);
    await expectThinkingLevel(page, 'Medium');
    await expectSliderDisplay(page, '#temperature', '0.8');
    await expectSliderDisplay(page, '#top-p', '0.90');
    await expectSliderDisplay(page, '#top-k', '40');
  });

  test('MS32-16: updating one model does not affect another model configuration', async ({
    page,
    semanticModelStudio,
    secondSemanticModelStudio,
  }) => {
    await openAiConfiguration(page, semanticModelStudio.id);
    await selectThinkingLevel(page, 'Medium');
    await setSliderValue(page, '#temperature', 1.1);
    await setSliderValue(page, '#top-p', 0.8);
    await setSliderValue(page, '#top-k', 45);

    await page.getByRole('button', {
      name: 'Save configuration',
    }).click();
    await expect(page.getByText('Configuration saved')).toBeVisible();
    await closeAiConfiguration(page);

    await openAiConfiguration(page, secondSemanticModelStudio.id);
    await selectThinkingLevel(page, 'High');
    await setSliderValue(page, '#temperature', 1.7);
    await setSliderValue(page, '#top-p', 0.7);
    await setSliderValue(page, '#top-k', 85);

    await page.getByRole('button', {
      name: 'Save configuration',
    }).click();
    await expect(page.getByText('Configuration saved')).toBeVisible();
    await closeAiConfiguration(page);

    // Update only the first model.
    await openAiConfiguration(page, semanticModelStudio.id);
    await selectThinkingLevel(page, 'Low');
    await setSliderValue(page, '#temperature', 0.4);
    await setSliderValue(page, '#top-p', 0.95);
    await setSliderValue(page, '#top-k', 20);

    await page.getByRole('button', {
      name: 'Save configuration',
    }).click();
    await expect(page.getByText('Configuration saved')).toBeVisible();
    await closeAiConfiguration(page);

    // The second model must retain its original configuration.
    await openAiConfiguration(page, secondSemanticModelStudio.id);
    await expectThinkingLevel(page, 'High');
    await expectSliderDisplay(page, '#temperature', '1.7');
    await expectSliderDisplay(page, '#top-p', '0.70');
    await expectSliderDisplay(page, '#top-k', '85');
  });


  test(
    'MS32-17: new generation job captures its effective AI configuration',
    async ({ page, semanticModelStudio }) => {
      await prepareSemanticModelForGeneration(page, semanticModelStudio.id);

      const expected = {
        thinking_level: 'high',
        temperature: 1.3,
        top_p: 0.8,
        top_k: 55,
      };

      await saveMS32Configuration(page, semanticModelStudio.id, {
        thinkingLevel: 'High',
        temperature: expected.temperature,
        topP: expected.top_p,
        topK: expected.top_k,
      });

      const job = await createMS32GenerationJob(
        page,
        semanticModelStudio.id,
      );

      expect(job.status).toBe('CREATED');

      const snapshot = readMS32PersistedSnapshot(
        semanticModelStudio.id,
        job.job_id,
      );

      expect(snapshot).toMatchObject(expected);
    },
  );

  test(
    'MS32-18: changing model configuration does not mutate an existing job snapshot',
    async ({ page, semanticModelStudio }) => {
      await prepareSemanticModelForGeneration(page, semanticModelStudio.id);

      const original = {
        thinking_level: 'high',
        temperature: 1.3,
        top_p: 0.8,
        top_k: 55,
      };

      await saveMS32Configuration(page, semanticModelStudio.id, {
        thinkingLevel: 'High',
        temperature: original.temperature,
        topP: original.top_p,
        topK: original.top_k,
      });

      const job = await createMS32GenerationJob(
        page,
        semanticModelStudio.id,
      );

      expect(job.status).toBe('CREATED');

      const snapshotAtCreation = readMS32PersistedSnapshot(
        semanticModelStudio.id,
        job.job_id,
      );

      expect(snapshotAtCreation).toMatchObject(original);

      await saveMS32Configuration(page, semanticModelStudio.id, {
        thinkingLevel: 'Medium',
        temperature: 0.6,
        topP: 0.95,
        topK: 25,
      });

      const snapshotAfterConfigurationChange = readMS32PersistedSnapshot(
        semanticModelStudio.id,
        job.job_id,
      );

      expect(snapshotAfterConfigurationChange).toEqual(snapshotAtCreation);
      expect(snapshotAfterConfigurationChange).toMatchObject(original);
    },
  );

  test(
    'MS32-19: resumed generation job retains its original AI configuration snapshot',
    async ({ page, multiChunkSemanticModelStudio }) => {
      // Real Ollama semantic generation can take several minutes.
      test.setTimeout(600_000);

      const configuredGateRoot =
        process.env.FORGE_E2E_GENERATION_GATE_DIR;

      expect(
        configuredGateRoot,
        'MS32-19 requires FORGE_E2E_GENERATION_GATE_DIR in the Playwright environment',
      ).toBeTruthy();

      expect(resolve(configuredGateRoot!)).toBe(configuredGateRoot);

      await prepareSemanticModelForGeneration(page, multiChunkSemanticModelStudio.id);

      const original = {
        thinking_level: 'high',
        temperature: 1.3,
        top_p: 0.8,
        top_k: 55,
      };

      await saveMS32Configuration(page, multiChunkSemanticModelStudio.id, {
        thinkingLevel: 'High',
        temperature: original.temperature,
        topP: original.top_p,
        topK: original.top_k,
      });

      const job = await createMS32GenerationJob(
        page,
        multiChunkSemanticModelStudio.id,
      );

      expect(job.status).toBe('CREATED');

      const gateDirectory = join(
        configuredGateRoot!,
        multiChunkSemanticModelStudio.id,
        job.job_id,
      );

      await mkdir(gateDirectory, { recursive: true });

      const chunk1Wait = join(gateDirectory, 'chunk-1.wait');
      const chunk1Reached = join(gateDirectory, 'chunk-1.reached');
      const chunk1Release = join(gateDirectory, 'chunk-1.release');

      const chunk2Wait = join(gateDirectory, 'chunk-2.wait');
      const chunk2Reached = join(gateDirectory, 'chunk-2.reached');
      const chunk2Release = join(gateDirectory, 'chunk-2.release');

      try {
        const snapshotAtCreation = readMS32PersistedSnapshot(
          multiChunkSemanticModelStudio.id,
          job.job_id,
        );

        expect(snapshotAtCreation).toMatchObject(original);

        // Hold the first execution at its first committed chunk.
        await writeFile(chunk1Wait, '');

        await controlMS32GenerationJob(
          page,
          multiChunkSemanticModelStudio.id,
          job.job_id,
          'start',
        );

        await waitForMS32GateMarker(chunk1Reached);

        const runningJob = await getMS32GenerationJob(
          page,
          multiChunkSemanticModelStudio.id,
          job.job_id,
        );

        expect(runningJob.status).toBe('RUNNING');

        // Request pause while the worker is held, then release it.
        await controlMS32GenerationJob(
          page,
          multiChunkSemanticModelStudio.id,
          job.job_id,
          'pause',
        );

        await writeFile(chunk1Release, 'release');

        await waitForMS32JobStatus(
          page,
          multiChunkSemanticModelStudio.id,
          job.job_id,
          'PAUSED',
        );

        const pausedSnapshot = readMS32PersistedSnapshot(
          multiChunkSemanticModelStudio.id,
          job.job_id,
        );

        expect(pausedSnapshot).toEqual(snapshotAtCreation);

        // Hold the resumed worker at the next chunk boundary.
        await writeFile(chunk2Wait, '');

        const resumedJob = await controlMS32GenerationJob(
          page,
          multiChunkSemanticModelStudio.id,
          job.job_id,
          'start',
        );

        expect(resumedJob.job_id).toBe(job.job_id);

        await waitForMS32GateMarker(chunk2Reached);

        const resumedRunningJob = await getMS32GenerationJob(
          page,
          multiChunkSemanticModelStudio.id,
          job.job_id,
        );

        expect(resumedRunningJob.status).toBe('RUNNING');

        await controlMS32GenerationJob(
          page,
          multiChunkSemanticModelStudio.id,
          job.job_id,
          'pause',
        );

        await writeFile(chunk2Release, 'release');

        await waitForMS32JobStatus(
          page,
          multiChunkSemanticModelStudio.id,
          job.job_id,
          'PAUSED',
        );

        const resumedSnapshot = readMS32PersistedSnapshot(
          multiChunkSemanticModelStudio.id,
          job.job_id,
        );

        expect(resumedSnapshot).toEqual(snapshotAtCreation);
        expect(resumedSnapshot).toMatchObject(original);
      } finally {
        // Release every gate even if an assertion or API operation fails.
        await writeFile(chunk1Release, 'release');
        await writeFile(chunk2Release, 'release');

        try {
          const latest = await getMS32GenerationJob(
            page,
            multiChunkSemanticModelStudio.id,
            job.job_id,
          );

          if (latest.status === 'RUNNING') {
            await controlMS32GenerationJob(
              page,
              multiChunkSemanticModelStudio.id,
              job.job_id,
              'pause',
            );
          }

          await expect.poll(
            async () => {
              const current = await getMS32GenerationJob(
                page,
                multiChunkSemanticModelStudio.id,
                job.job_id,
              );

              return !['PREPARING', 'QUEUED', 'RUNNING'].includes(
                current.status,
              );
            },
            { timeout: 120_000, intervals: [250, 500, 1000] },
          ).toBe(true);

          await rm(gateDirectory, { recursive: true, force: true });
        } catch {
          // Preserve the gate directory if worker shutdown cannot be confirmed.
          // This avoids deleting markers while a backend worker may still need them.
        }
      }
    },
  );

  test(
    'MS32-20: subsequent generation job captures the newly saved configuration',
    async ({ page, semanticModelStudio }) => {
      await prepareSemanticModelForGeneration(page, semanticModelStudio.id);

      const firstConfiguration = {
        thinking_level: 'high',
        temperature: 1.3,
        top_p: 0.8,
        top_k: 55,
      };

      await saveMS32Configuration(page, semanticModelStudio.id, {
        thinkingLevel: 'High',
        temperature: firstConfiguration.temperature,
        topP: firstConfiguration.top_p,
        topK: firstConfiguration.top_k,
      });

      const firstJob = await createMS32GenerationJob(
        page,
        semanticModelStudio.id,
      );

      expect(firstJob.status).toBe('CREATED');

      const firstSnapshot = readMS32PersistedSnapshot(
        semanticModelStudio.id,
        firstJob.job_id,
      );

      expect(firstSnapshot).toMatchObject(firstConfiguration);

      const secondConfiguration = {
        thinking_level: 'medium',
        temperature: 0.6,
        top_p: 0.95,
        top_k: 25,
      };

      await saveMS32Configuration(page, semanticModelStudio.id, {
        thinkingLevel: 'Medium',
        temperature: secondConfiguration.temperature,
        topP: secondConfiguration.top_p,
        topK: secondConfiguration.top_k,
      });

      const secondJob = await createMS32GenerationJob(
        page,
        semanticModelStudio.id,
      );

      expect(secondJob.status).toBe('CREATED');
      expect(secondJob.job_id).not.toBe(firstJob.job_id);

      const secondSnapshot = readMS32PersistedSnapshot(
        semanticModelStudio.id,
        secondJob.job_id,
      );

      expect(secondSnapshot).toMatchObject(secondConfiguration);

      // The earlier job must retain its original effective configuration.
      expect(
        readMS32PersistedSnapshot(semanticModelStudio.id, firstJob.job_id),
      ).toEqual(firstSnapshot);
    },
  );


});
