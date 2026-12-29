import {
  test,
  expect,
  Browser,
  BrowserContext,
  Page,
  TestInfo,
} from '@playwright/test';
import { randomUUID } from 'node:crypto';
import { getE2EEnvironment } from '../support/e2e-environment';

const ENTITY = 'TestRecord';
const TARGET_ROWS = 12;
const environment = getE2EEnvironment('development');

interface Scenario {
  modelId: string;
  modelName: string;
}

interface GenerationJob {
  data_model_id: string;
  job_id: string;
  status: string;
  total_target_rows: number;
  total_generated_rows: number;
  progress: number;
}

let setupContext: BrowserContext | undefined;
let scenario: Scenario | undefined;
let createdModelName: string | undefined;

function requireScenario(): Scenario {
  if (!scenario) {
    throw new Error('MS30 shared generation scenario was not initialized.');
  }
  return scenario;
}

function generationUrl(modelId: string, jobId?: string): string {
  const base = `/workspace/${modelId}/data-model/generate`;
  return jobId ? `${base}/${jobId}` : base;
}

async function getApiAuthorizationHeaders(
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

  expect(
    session?.accessToken,
    'Authenticated E2E session should contain an access token',
  ).toBeTruthy();
  expect(session?.tokenType).toBe('Bearer');

  return {
    Authorization: `${session!.tokenType} ${session!.accessToken}`,
  };
}

async function getGenerationJob(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<GenerationJob> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}`,
    { headers: await getApiAuthorizationHeaders(page) },
  );

  expect(response.status()).toBe(200);
  return await response.json() as GenerationJob;
}

async function listGenerationJobs(
  page: Page,
  modelId: string,
): Promise<GenerationJob[]> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/generation`,
    { headers: await getApiAuthorizationHeaders(page) },
  );

  expect(response.status()).toBe(200);
  return await response.json() as GenerationJob[];
}

async function createGenerationJob(
  page: Page,
  modelId: string,
): Promise<GenerationJob> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.post(
    `${origin}/api/v1/data-models/${modelId}/generation`,
    {
      headers: await getApiAuthorizationHeaders(page),
      data: {},
    },
  );

  expect(
    response.status(),
    `Generation job creation failed: ${await response.text()}`,
  ).toBe(201);

  return await response.json() as GenerationJob;
}

async function createScenarioModel(page: Page): Promise<Scenario> {
  const uniqueId = `${Date.now()}-${randomUUID().slice(0, 8)}`;
  const modelName = `FORGE MS30 E2E ${uniqueId}`;

  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();

  await page.locator('.create-dataModel-card').click();

  const dialog = page.getByRole('dialog', { name: 'New Data Model' });
  await expect(dialog).toBeVisible();
  await page.locator('#data-model-name').fill(modelName);
  await page.locator('#data-model-description').fill(
    `MS30 generation lifecycle scenarios ${uniqueId}`,
  );

  const saveButton = dialog.locator('button.save-button');
  await expect(saveButton).toBeEnabled();
  await saveButton.click();

  await expect(page).toHaveURL(
    /\/workspace\/[^/]+\/model-studio$/,
    { timeout: 30_000 },
  );

  const match = page.url().match(/\/workspace\/([^/]+)\/model-studio$/);
  expect(match, 'Expected model ID in Model Studio URL').not.toBeNull();

  return {
    modelId: match![1],
    modelName,
  };
}

async function importGenerationSpecification(
  page: Page,
  modelId: string,
): Promise<void> {
  await page.getByRole('button', { name: /CSV Specification/ }).click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/specification-wizard$`),
  );

  await page.getByRole('tab', {
    name: 'Entities',
    exact: true,
  }).click();

  await page.locator('#csv-section-input').fill([
    'entity,description,population_count,population_scaling',
    `${ENTITY},MS30 generation lifecycle test entity,${TARGET_ROWS},FIXED`,
  ].join('\n'));

  await page.getByRole('tab', {
    name: 'Fields & Keys',
    exact: true,
  }).click();

  await page.locator('#csv-section-input').fill([
    [
      'entity', 'field', 'type', 'identity_position',
      'identity_strategy', 'generation_strategy', 'distribution',
      'generator', 'minimum', 'maximum', 'minimum_length',
      'maximum_length', 'character_set', 'pattern',
      'semantic_description', 'semantic_mode', 'values',
    ].join(','),
    [
      ENTITY, 'RECORD_ID', 'IDENTIFIER', '1',
      'SEQUENTIAL_ID', '', '', '', '', '', '', '', '', '', '', '', '',
    ].join(','),
  ].join('\n'));

  const emptySections: Record<string, string> = {
    'Foreign Keys': 'source_entity,source_fields,target_entity',
    Relationships:
      'source_entity,target_entity,type,source_participation,target_participation',
    Constraints: 'entity,field,operator,value',
  };

  for (const [section, csv] of Object.entries(emptySections)) {
    await page.getByRole('tab', {
      name: section,
      exact: true,
    }).click();
    await page.locator('#csv-section-input').fill(csv);
  }

  await page.getByRole('button', {
    name: /^Prepare replacement$/,
  }).click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/model-validation$`),
    { timeout: 60_000 },
  );

  await expect(
    page.getByRole('heading', {
      name: 'Model Validation',
      exact: true,
    }),
  ).toBeVisible();

  const confirmButton = page.getByRole('button', {
    name: 'Confirm replacement',
    exact: true,
  });

  await expect(confirmButton).toBeEnabled({ timeout: 60_000 });

  page.once('dialog', async (dialog) => {
    await dialog.accept();
  });

  await confirmButton.click();

  await expect(
    page.getByText('Specification replacement complete'),
  ).toBeVisible({ timeout: 60_000 });

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/model-validation$`),
  );

  await page.goto(`/workspace/${modelId}/model-studio`);

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/model-studio$`),
    { timeout: 60_000 },
  );
}

async function prepareModel(browser: Browser): Promise<void> {
  setupContext = await browser.newContext({
    baseURL: environment.frontendBaseURL,
    storageState: environment.authStatePath,
  });

  const page = await setupContext.newPage();
  const model = await createScenarioModel(page);
  createdModelName = model.modelName;

  await importGenerationSpecification(page, model.modelId);

  await page.getByRole('button', {
    name: 'Continue to Validation',
    exact: true,
  }).click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${model.modelId}/model-validation$`),
  );

  await expect(
    page.getByText('Ready for Population', { exact: true }),
  ).toBeVisible({ timeout: 60_000 });

  await page.getByRole('button', {
    name: 'Continue to Population',
    exact: true,
  }).click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${model.modelId}/data-model/population$`),
  );

  await expect(
    page.getByRole('heading', {
      name: 'Population Plan',
      exact: true,
    }),
  ).toBeVisible();

  await expect(page.locator('#population-target')).toBeVisible();

  await page.getByRole('button', {
    name: 'Review & Accept Plan',
    exact: true,
  }).click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${model.modelId}/data-model/generate$`),
    { timeout: 60_000 },
  );

  scenario = model;
}

async function deleteScenarioModel(): Promise<void> {
  if (!setupContext || !createdModelName) return;

  const page = await setupContext.newPage();
  try {
    await page.goto('/workspace');

    await expect(page.locator('app-workspace')).toBeVisible();

    const card = page.locator('.dataModel-card').filter({
      has: page.getByRole('heading', {
        name: createdModelName,
        exact: true,
      }),
    });

    const count = await card.count();
    if (count === 0) return;

    expect(
      count,
      'Cleanup must identify exactly one MS30-owned model before deletion',
    ).toBe(1);
    const actionsButton = card.getByRole('button', {
      name: 'Data Model actions',
    });
    await actionsButton.click({ timeout: 8_000 });

    const expanded = await actionsButton.getAttribute('aria-expanded');
    await expect(actionsButton).toHaveAttribute('aria-expanded', 'true', {
      timeout: 5_000,
    });

    const menu = card.getByRole('menu');
    await expect(menu).toBeVisible({ timeout: 5_000 });

    const editMenuItem = menu.getByRole('menuitem', {
      name: /Edit/,
    });

    await expect(editMenuItem).toBeVisible({ timeout: 5_000 });

    await editMenuItem.click({ timeout: 8_000 });

    const editDialog = page.getByRole('dialog', {
      name: 'Edit Data Model',
    });

    await expect(editDialog).toBeVisible();

    await editDialog.locator('button.delete-button').click();

    const confirmation = page.getByRole('dialog', {
      name: 'Delete this Data Model?',
    });

    await expect(confirmation).toBeVisible();
    await expect(confirmation).toContainText(createdModelName);

    const confirmButton = confirmation.locator('button.confirm-button');
    await expect(confirmButton).toBeEnabled();
    await confirmButton.click();

    await expect(card).toHaveCount(0, { timeout: 30_000 });
  } finally {
    await page.close();
  }
}

async function attachEvidence(
  testInfo: TestInfo,
  filename: string,
  evidence: Record<string, unknown>,
): Promise<void> {
  await testInfo.attach(filename, {
    body: JSON.stringify(evidence, null, 2),
    contentType: 'application/json',
  });
}


interface EntityProposal {
  proposal_id: string;
  name: string;
  description: string;
  population: number;
  reasoning: string;
}

function makeProposal(overrides: Partial<EntityProposal> = {}): EntityProposal {
  return {
    proposal_id: 'ms16-proposal-001',
    name: 'CUSTOMER',
    description: 'Enterprise customer master data.',
    population: 50_000,
    reasoning: 'A customer master entity represents the enterprise customer population.',
    ...overrides,
  };
}


test.describe('MS27 - Error handling', () => {
  test.describe.configure({ timeout: 600_000 });

  test.beforeAll(async ({ browser }) => {
    await prepareModel(browser);
  });

  test.afterAll(async () => {
    try {
      await deleteScenarioModel();
    } finally {
      await setupContext?.close();
      setupContext = undefined;
    }
  });

  test('MS27-01: Proposal acceptance survives activity tracking failure', async ({
    page,
  }) => {
    const current = requireScenario();
    const proposal = makeProposal({
      proposal_id: 'ms27-acceptance-tracking-failure',
    });

    await page.goto(`/workspace/${current.modelId}/model-studio`);

    await page.locator('app-specification-entry-panel')
      .getByRole('button', { name: /Add Entity/ })
      .click();

    const dialog = page.getByRole('dialog', {
      name: 'Add Entity',
      exact: true,
    });
    await expect(dialog).toBeVisible();

    await page.route('**/api/v1/ai/entities/propose', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(proposal),
      });
    });

    await page.route('**/api/v1/ai/proposals/activity', async (route) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Activity tracking unavailable.' }),
      });
    });

    await dialog.locator(
      'app-ai-assist-panel textarea[aria-label="Describe what you want FORGE AI to propose"]',
    ).fill('Create a customer entity.');

    await dialog.getByRole('button', {
      name: 'Generate with FORGE AI',
      exact: true,
    }).click();

    await expect(dialog.locator('.entity-ai-proposal'))
      .toContainText(proposal.name);

    const activityResponse = page.waitForResponse((response) =>
      response.request().method() === 'POST' &&
      new URL(response.url()).pathname.endsWith('/api/v1/ai/proposals/activity'),
    );

    await dialog.locator('.entity-use-proposal-button').click();

    expect((await activityResponse).status()).toBe(500);
    await expect(dialog.locator('#entity-name')).toHaveValue(proposal.name);
    await expect(dialog.locator('#entity-description'))
      .toHaveValue(proposal.description);
    await expect(dialog.locator('#entity-population'))
      .toHaveValue(String(proposal.population));
  });

  test('MS27-02: Display API-reported generation failure details', async ({
    page,
  }) => {
    const current = requireScenario();

    await page.goto(generationUrl(current.modelId));

    const createdJob = await createGenerationJob(page, current.modelId);
    const failureMessage = 'MS27 simulated generation execution failure.';
    const jobApiPath =
      `/api/v1/data-models/${current.modelId}/generation/${createdJob.job_id}`;

    await page.route(
      (url) => new URL(url).pathname === jobApiPath,
      async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          json: {
            ...createdJob,
            status: 'FAILED',
            error: failureMessage,
          },
        });
      },
    );

    await page.goto(generationUrl(current.modelId, createdJob.job_id));

    const statusCard = page.locator('.generation-status-card');
    await expect(statusCard).toContainText('Failed');
    await expect(statusCard).toContainText(failureMessage);
  });
});
