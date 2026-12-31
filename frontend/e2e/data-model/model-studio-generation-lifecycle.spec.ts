import {
  test,
  expect,
  Browser,
  BrowserContext,
  Page,
  TestInfo,
} from '@playwright/test';
import { randomUUID } from 'node:crypto';
import { access, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { getE2EEnvironment } from '../support/e2e-environment';

const ENTITY = 'TestRecord';
const TARGET_ROWS = 12;
const environment = getE2EEnvironment('development');


interface GenerationCheckpointChunk {
  chunk_number: number;
  row_count: number;
  artifact: {
    sha256: string;
    size_bytes: number;
  };
}

interface GenerationCheckpoint {
  job_id: string;
  data_model_id: string;
  entities: Record<string, {
    chunks: GenerationCheckpointChunk[];
  }>;
}

async function getGenerationCheckpoint(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<GenerationCheckpoint | null> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}/checkpoint`,
    { headers: await getApiAuthorizationHeaders(page) },
  );

  if (response.status() === 404) return null;

  expect(
    response.status(),
    `Checkpoint request failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as GenerationCheckpoint;
}

function getSavedChunkCount(checkpoint: GenerationCheckpoint): number {
  return Object.values(checkpoint.entities).reduce(
    (total, entity) => total + entity.chunks.length,
    0,
  );
}

function getCheckpointGeneratedRows(checkpoint: GenerationCheckpoint): number {
  return Object.values(checkpoint.entities).reduce(
    (total, entity) => total + entity.chunks.reduce(
      (entityTotal, chunk) => entityTotal + chunk.row_count,
      0,
    ),
    0,
  );
}

async function waitForFile(
  filename: string,
  timeoutMs = 30_000,
): Promise<void> {
  const deadline = Date.now() + timeoutMs;

  while (Date.now() < deadline) {
    try {
      await access(filename);
      return;
    } catch {
      await new Promise((resolve) => setTimeout(resolve, 100));
    }
  }

  throw new Error(`Timed out waiting for file: ${filename}`);
}


interface Scenario {
  modelId: string;
  modelName: string;
}

interface GenerationEntityFixture {
  name: string;
  description: string;
  rows: number;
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
  entities: GenerationEntityFixture[] = [{
    name: ENTITY,
    description: 'MS30 generation lifecycle test entity',
    rows: TARGET_ROWS,
  }],
): Promise<void> {
  if (entities.length === 0) {
    throw new Error('At least one generation entity is required.');
  }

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
    ...entities.map((entity) => [
      entity.name,
      entity.description,
      entity.rows,
      'FIXED',
    ].join(',')),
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
    ...entities.map((entity) => [
      entity.name, 'RECORD_ID', 'IDENTIFIER', '1',
      'SEQUENTIAL_ID', '', '', '', '', '', '', '', '', '', '', '', '',
    ].join(',')),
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

async function finishModelPreparation(
  page: Page,
  model: Scenario,
  entities: GenerationEntityFixture[],
): Promise<void> {
  await importGenerationSpecification(page, model.modelId, entities);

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

async function deleteModelByName(
  page: Page,
  modelName: string,
): Promise<void> {
  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();

  const card = page.locator('.dataModel-card').filter({
    has: page.getByRole('heading', {
      name: modelName,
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
  await expect(confirmation).toContainText(modelName);

  const confirmButton = confirmation.locator('button.confirm-button');
  await expect(confirmButton).toBeEnabled();
  await confirmButton.click();

  await expect(card).toHaveCount(0, { timeout: 30_000 });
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
  const body = JSON.stringify(evidence, null, 2);
  const evidenceDir = process.env.FORGE_E2E_EVIDENCE_DIR;

  if (evidenceDir) {
    await mkdir(evidenceDir, { recursive: true });
    await writeFile(
      path.join(evidenceDir, filename),
      `${body}\n`,
      'utf8',
    );
  }

  await testInfo.attach(filename, {
    body,
    contentType: 'application/json',
  });
}

test.describe('MS30 - Generation lifecycle', () => {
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

  test('MS30-01: A new generation job starts and completes', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();

    await page.goto(generationUrl(current.modelId));

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${current.modelId}/data-model/generate$`),
    );

    await page.getByRole('button', {
      name: 'Start Generation',
      exact: true,
    }).click();

    await expect(
      page.getByText('Generation completed', { exact: true }),
    ).toBeVisible({ timeout: 240_000 });

    await expect(page).toHaveURL(
      new RegExp(
        `/workspace/${current.modelId}/data-model/generate/[^/]+$`,
      ),
      { timeout: 60_000 },
    );

    const match = page.url().match(/\/data-model\/generate\/([^/]+)$/);
    expect(match, 'Expected job ID in job-specific Generate URL').not.toBeNull();

    const jobId = match![1];
    const job = await getGenerationJob(page, current.modelId, jobId);

    expect(job.data_model_id).toBe(current.modelId);
    expect(job.job_id).toBe(jobId);
    expect(job.status).toBe('COMPLETED');
    expect(job.total_target_rows).toBe(TARGET_ROWS);
    expect(job.total_generated_rows).toBe(TARGET_ROWS);
    expect(job.progress).toBe(1);

    // Continue through the actual Generate workflow action.
    await page.getByRole('button', {
      name: 'Continue to Results',
      exact: true,
    }).click();

    const expectedResultsUrl =
      `/workspace/${current.modelId}/data-model/results/${jobId}`;

    await expect(page).toHaveURL(
      new RegExp(`${expectedResultsUrl}$`),
      { timeout: 60_000 },
    );

    // Verify the persisted execution summary is rendered.
    const executionSummary = page.locator(
      'app-results-execution-summary',
    );

    await expect(
      executionSummary.getByText('Generation completed', {
        exact: true,
      }),
    ).toBeVisible({ timeout: 60_000 });

    await expect(
      executionSummary.getByText(
        /12\s*\/\s*12\s*rows generated/,
      ),
    ).toBeVisible();

    // Verify generated artifacts are loaded into the Results table.
    await expect(
      page.getByRole('heading', {
        name: 'Generated Files',
        exact: true,
      }),
    ).toBeVisible();

    const generatedFileRows = page.locator(
      'app-generated-files .simple-table-row',
    );

    await expect(generatedFileRows.first()).toBeVisible({
      timeout: 60_000,
    });

    const generatedFileCount = await generatedFileRows.count();
    expect(generatedFileCount).toBeGreaterThan(0);

    const firstGeneratedFile =
      (await generatedFileRows.first().innerText()).trim();

    // The Results component automatically selects the first artifact
    // and loads its preview.
    const previewRows = page.locator(
      'app-artifact-preview .simple-table-row',
    );

    await expect(previewRows.first()).toBeVisible({
      timeout: 60_000,
    });

    const previewRowCount = await previewRows.count();
    expect(previewRowCount).toBeGreaterThan(0);

    const resultsUrl = page.url();

    await attachEvidence(testInfo, 'ms30-01-new-job-completed.json', {
      model_id: current.modelId,
      job_id: jobId,
      status: job.status,
      total_target_rows: job.total_target_rows,
      total_generated_rows: job.total_generated_rows,
      progress: job.progress,
      resulting_url: resultsUrl,
      results_page: {
        execution_status_visible: true,
        generated_rows_visible: true,
        generated_file_count: generatedFileCount,
        first_generated_file: firstGeneratedFile,
        preview_row_count: previewRowCount,
      },
    });
  });

  test('MS30-02: An existing CREATED job starts through Retry Start', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();

    await page.goto(generationUrl(current.modelId));

    const beforeCreation = await listGenerationJobs(page, current.modelId);

    const createdJob = await createGenerationJob(page, current.modelId);

    expect(createdJob.data_model_id).toBe(current.modelId);
    expect(createdJob.job_id).toBeTruthy();
    expect(createdJob.status).toBe('CREATED');
    expect(createdJob.total_target_rows).toBe(TARGET_ROWS);
    expect(createdJob.total_generated_rows).toBe(0);
    expect(
      beforeCreation.some((job) => job.job_id === createdJob.job_id),
    ).toBe(false);

    const persistedCreatedJob = await getGenerationJob(
      page,
      current.modelId,
      createdJob.job_id,
    );

    expect(persistedCreatedJob.status).toBe('CREATED');
    expect(persistedCreatedJob.job_id).toBe(createdJob.job_id);

    await page.goto(generationUrl(current.modelId, createdJob.job_id));

    await expect(page).toHaveURL(
      new RegExp(
        `/workspace/${current.modelId}/data-model/generate/${createdJob.job_id}$`,
      ),
    );

    await expect(
      page.getByRole('button', {
        name: 'Retry Start',
        exact: true,
      }),
    ).toBeVisible();

    await expect(
      page.getByRole('button', {
        name: 'Retry Start',
        exact: true,
      }),
    ).toBeEnabled();

    await page.getByRole('button', {
      name: 'Retry Start',
      exact: true,
    }).click();

    await expect(
      page.getByText('Generation completed', { exact: true }),
    ).toBeVisible({ timeout: 240_000 });

    const completedJob = await getGenerationJob(
      page,
      current.modelId,
      createdJob.job_id,
    );

    expect(completedJob.data_model_id).toBe(current.modelId);
    expect(completedJob.job_id).toBe(createdJob.job_id);
    expect(completedJob.status).toBe('COMPLETED');
    expect(completedJob.total_target_rows).toBe(TARGET_ROWS);
    expect(completedJob.total_generated_rows).toBe(TARGET_ROWS);
    expect(completedJob.progress).toBe(1);

    const jobsAfterRetry = await listGenerationJobs(page, current.modelId);

    expect(jobsAfterRetry).toHaveLength(beforeCreation.length + 1);
    expect(
      jobsAfterRetry.filter((job) => job.job_id === createdJob.job_id),
    ).toHaveLength(1);

    await attachEvidence(testInfo, 'ms30-02-created-job-retry.json', {
      model_id: current.modelId,
      job_id: createdJob.job_id,
      initial_status: persistedCreatedJob.status,
      final_status: completedJob.status,
      total_target_rows: completedJob.total_target_rows,
      total_generated_rows: completedJob.total_generated_rows,
      progress: completedJob.progress,
      job_count_before_creation: beforeCreation.length,
      job_count_after_retry: jobsAfterRetry.length,
      created_job_occurrences: jobsAfterRetry.filter(
        (job) => job.job_id === createdJob.job_id,
      ).length,
      resulting_url: page.url(),
    });
  });

  test('MS30-03: A duplicate start is rejected while generation is running', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();
    const configuredGateRoot = process.env.FORGE_E2E_GENERATION_GATE_DIR;

    expect(
      configuredGateRoot,
      'MS30-03 requires FORGE_E2E_GENERATION_GATE_DIR in the Playwright environment',
    ).toBeTruthy();
    expect(path.isAbsolute(configuredGateRoot!)).toBe(true);

    await page.goto(generationUrl(current.modelId));

    const jobsBefore = await listGenerationJobs(page, current.modelId);
    const createdJob = await createGenerationJob(page, current.modelId);

    expect(createdJob.status).toBe('CREATED');
    expect(createdJob.total_target_rows).toBe(TARGET_ROWS);

    const gateDirectory = path.join(
      configuredGateRoot!,
      current.modelId,
      createdJob.job_id,
    );
    await mkdir(gateDirectory, { recursive: true });

    const waitMarker = path.join(gateDirectory, 'chunk-1.wait');
    const reachedMarker = path.join(gateDirectory, 'chunk-1.reached');
    const releaseMarker = path.join(gateDirectory, 'chunk-1.release');

    await writeFile(waitMarker, '');

    let gatedJob: GenerationJob | undefined;
    let duplicateResponseStatus: number | undefined;
    let duplicateResponseBody: unknown;
    let jobAfterDuplicate: GenerationJob | undefined;
    let jobsAfterDuplicate: GenerationJob[] = [];
    let completedJob: GenerationJob | undefined;

    try {
      await page.goto(generationUrl(current.modelId, createdJob.job_id));

      const startPath =
        `/api/v1/data-models/${current.modelId}` +
        `/generation/${createdJob.job_id}/start`;

      const firstStartResponse = page.waitForResponse((response) => (
        response.request().method() === 'POST' &&
        new URL(response.url()).pathname === startPath
      ));

      await page.getByRole('button', {
        name: 'Retry Start',
        exact: true,
      }).click();

      const acceptedStart = await firstStartResponse;
      expect(
        acceptedStart.status(),
        `Initial start failed: ${await acceptedStart.text()}`,
      ).toBe(200);

      await expect.poll(
        async () => {
          try {
            await access(reachedMarker);
            return true;
          } catch {
            return false;
          }
        },
        { timeout: 30_000, intervals: [50, 100, 250, 500] },
      ).toBe(true);

      gatedJob = await getGenerationJob(
        page,
        current.modelId,
        createdJob.job_id,
      );

      expect(gatedJob.status).toBe('RUNNING');
      expect(gatedJob.total_generated_rows).toBeGreaterThan(0);

      // The worker is held at the chunk boundary and still owns its lease.
      const origin = new URL(page.url()).origin;
      const duplicateResponse = await page.context().request.post(
        `${origin}${startPath}`,
        {
          headers: await getApiAuthorizationHeaders(page),
          data: {},
        },
      );

      duplicateResponseStatus = duplicateResponse.status();
      duplicateResponseBody = await duplicateResponse.json();

      expect(duplicateResponseStatus).toBe(409);
      expect(duplicateResponseBody).toMatchObject({
        detail: 'Generation job is already being prepared or executed. Please try again.',
      });

      jobAfterDuplicate = await getGenerationJob(
        page,
        current.modelId,
        createdJob.job_id,
      );

      expect(jobAfterDuplicate.job_id).toBe(gatedJob.job_id);
      expect(jobAfterDuplicate.status).toBe('RUNNING');
      expect(jobAfterDuplicate.total_generated_rows).toBe(
        gatedJob.total_generated_rows,
      );

      jobsAfterDuplicate = await listGenerationJobs(page, current.modelId);

      expect(jobsAfterDuplicate).toHaveLength(jobsBefore.length + 1);
      expect(
        jobsAfterDuplicate.filter(
          (job) => job.job_id === createdJob.job_id,
        ),
      ).toHaveLength(1);
    } finally {
      // Always release the original worker, even when an assertion fails.
      await writeFile(releaseMarker, 'release');
    }

    await expect.poll(
      async () => (
        await getGenerationJob(page, current.modelId, createdJob.job_id)
      ).status,
      { timeout: 240_000, intervals: [250, 500, 1000] },
    ).toBe('COMPLETED');

    completedJob = await getGenerationJob(
      page,
      current.modelId,
      createdJob.job_id,
    );

    expect(completedJob.job_id).toBe(createdJob.job_id);
    expect(completedJob.status).toBe('COMPLETED');
    expect(completedJob.total_target_rows).toBe(TARGET_ROWS);
    expect(completedJob.total_generated_rows).toBe(TARGET_ROWS);
    expect(completedJob.progress).toBe(1);

    const jobsAfterCompletion = await listGenerationJobs(
      page,
      current.modelId,
    );

    expect(jobsAfterCompletion).toHaveLength(jobsBefore.length + 1);
    expect(
      jobsAfterCompletion.filter(
        (job) => job.job_id === createdJob.job_id,
      ),
    ).toHaveLength(1);

    await attachEvidence(
      testInfo,
      'ms30-03-duplicate-start-rejected.json',
      {
        model_id: current.modelId,
        job_id: createdJob.job_id,
        initial_status: createdJob.status,
        gated_execution: {
          status: gatedJob?.status,
          generated_rows: gatedJob?.total_generated_rows,
        },
        duplicate_start: {
          response_status: duplicateResponseStatus,
          response_body: duplicateResponseBody,
          persisted_status: jobAfterDuplicate?.status,
          generated_rows_unchanged:
            jobAfterDuplicate?.total_generated_rows ===
            gatedJob?.total_generated_rows,
        },
        final_execution: {
          status: completedJob.status,
          generated_rows: completedJob.total_generated_rows,
          progress: completedJob.progress,
        },
        job_count_before_creation: jobsBefore.length,
        job_count_after_duplicate: jobsAfterDuplicate.length,
        job_count_after_completion: jobsAfterCompletion.length,
      },
    );

    await rm(gateDirectory, { recursive: true, force: true });
  });

  test('MS30-04: A failed start request can be retried successfully', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();

    await page.goto(generationUrl(current.modelId));

    const jobsBefore = await listGenerationJobs(page, current.modelId);
    const createdJob = await createGenerationJob(page, current.modelId);

    expect(createdJob.status).toBe('CREATED');

    await page.goto(generationUrl(current.modelId, createdJob.job_id));

    await expect(
      page.getByRole('button', {
        name: 'Retry Start',
        exact: true,
      }),
    ).toBeEnabled();

    const failureMessage =
      'MS30 simulated start failure. Please retry generation.';

    const startPath =
      `/api/v1/data-models/${current.modelId}` +
      `/generation/${createdJob.job_id}/start`;

    let startAttempts = 0;

    await page.route(
      (url) => url.pathname === startPath,
      async (route) => {
        if (route.request().method() !== 'POST') {
          await route.continue();
          return;
        }

        startAttempts += 1;

        if (startAttempts === 1) {
          await route.fulfill({
            status: 503,
            contentType: 'application/json',
            body: JSON.stringify({
              detail: failureMessage,
            }),
          });
          return;
        }

        await route.continue();
      },
    );

    const firstStartResponse = page.waitForResponse((response) => (
      response.request().method() === 'POST' &&
      new URL(response.url()).pathname === startPath
    ));

    await page.getByRole('button', {
      name: 'Retry Start',
      exact: true,
    }).click();

    const failedResponse = await firstStartResponse;
    expect(failedResponse.status()).toBe(503);

    const statusCard = page.locator('.generation-status-card');

    await expect(statusCard).toContainText('Generation failed');
    await expect(statusCard).toContainText(failureMessage);

    const persistedAfterFailure = await getGenerationJob(
      page,
      current.modelId,
      createdJob.job_id,
    );

    expect(persistedAfterFailure.job_id).toBe(createdJob.job_id);
    expect(persistedAfterFailure.status).toBe('CREATED');
    expect(persistedAfterFailure.total_generated_rows).toBe(0);

    await expect(
      page.getByRole('button', {
        name: 'Retry Start',
        exact: true,
      }),
    ).toBeEnabled();

    const secondStartResponse = page.waitForResponse((response) => (
      response.request().method() === 'POST' &&
      new URL(response.url()).pathname === startPath &&
      response.status() < 500
    ));

    await page.getByRole('button', {
      name: 'Retry Start',
      exact: true,
    }).click();

    const successfulResponse = await secondStartResponse;
    expect(successfulResponse.status()).toBe(200);

    await expect(
      page.getByText('Generation completed', { exact: true }),
    ).toBeVisible({ timeout: 240_000 });

    const completedJob = await getGenerationJob(
      page,
      current.modelId,
      createdJob.job_id,
    );

    expect(completedJob.job_id).toBe(createdJob.job_id);
    expect(completedJob.status).toBe('COMPLETED');
    expect(completedJob.total_target_rows).toBe(TARGET_ROWS);
    expect(completedJob.total_generated_rows).toBe(TARGET_ROWS);
    expect(completedJob.progress).toBe(1);

    const jobsAfterRetry = await listGenerationJobs(
      page,
      current.modelId,
    );

    expect(jobsAfterRetry).toHaveLength(jobsBefore.length + 1);
    expect(
      jobsAfterRetry.filter(
        (job) => job.job_id === createdJob.job_id,
      ),
    ).toHaveLength(1);

    expect(startAttempts).toBe(2);

    await attachEvidence(
      testInfo,
      'ms30-04-failed-start-retry-recovered.json',
      {
        model_id: current.modelId,
        job_id: createdJob.job_id,
        initial_status: createdJob.status,
        first_start: {
          response_status: failedResponse.status(),
          error_message: failureMessage,
          persisted_status: persistedAfterFailure.status,
          retry_available: true,
        },
        second_start: {
          response_status: successfulResponse.status(),
          final_status: completedJob.status,
          generated_rows: completedJob.total_generated_rows,
          progress: completedJob.progress,
        },
        start_attempts: startAttempts,
        duplicate_job_count: jobsAfterRetry.filter(
          (job) => job.job_id === createdJob.job_id,
        ).length,
      },
    );
  });



  test('MS30-05: An interrupted job resumes from its persisted checkpoint', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();

    const gateRoot = process.env.FORGE_E2E_GENERATION_GATE_DIR;
    const restartRoot = process.env.FORGE_E2E_BACKEND_RESTART_DIR;

    expect(gateRoot, 'Generation gate directory must be configured').toBeTruthy();
    expect(restartRoot, 'Backend restart supervisor must be configured').toBeTruthy();

    await page.goto(generationUrl(current.modelId));

    const gateDirectory = path.join(gateRoot!, current.modelId);
    const job = await createGenerationJob(page, current.modelId);

    expect(job.status).toBe('CREATED');

    const jobGateDirectory = path.join(gateDirectory, job.job_id);
    await mkdir(jobGateDirectory, { recursive: true });
    await writeFile(path.join(jobGateDirectory, 'chunk-1.wait'), 'wait');

    await page.goto(generationUrl(current.modelId, job.job_id));

    await expect(
      page.getByRole('button', { name: 'Retry Start', exact: true }),
    ).toBeEnabled();

    await page.getByRole('button', {
      name: 'Retry Start',
      exact: true,
    }).click();

    const reachedMarker = path.join(jobGateDirectory, 'chunk-1.reached');
    await waitForFile(reachedMarker, 180_000);

    const interruptedBeforeRestart = await getGenerationJob(
      page,
      current.modelId,
      job.job_id,
    );

    expect(interruptedBeforeRestart.status).toBe('RUNNING');
    expect(interruptedBeforeRestart.total_generated_rows).toBeGreaterThan(0);

    const checkpointBeforeRestart = await getGenerationCheckpoint(
      page,
      current.modelId,
      job.job_id,
    );

    expect(checkpointBeforeRestart).not.toBeNull();
    expect(checkpointBeforeRestart!.job_id).toBe(job.job_id);
    expect(checkpointBeforeRestart!.data_model_id).toBe(current.modelId);

    const chunksBeforeRestart = getSavedChunkCount(checkpointBeforeRestart!);
    const rowsBeforeRestart = getCheckpointGeneratedRows(checkpointBeforeRestart!);

    expect(chunksBeforeRestart).toBeGreaterThan(0);
    expect(rowsBeforeRestart).toBe(interruptedBeforeRestart.total_generated_rows);

    for (const entity of Object.values(checkpointBeforeRestart!.entities)) {
      for (const chunk of entity.chunks) {
        expect(chunk.chunk_number).toBeGreaterThan(0);
        expect(chunk.row_count).toBeGreaterThan(0);
        expect(chunk.artifact.sha256).toBeTruthy();
        expect(chunk.artifact.size_bytes).toBeGreaterThan(0);
      }
    }

    const requestPath = path.join(restartRoot!, 'restart.request');
    const ackPath = path.join(restartRoot!, 'restart.ack');

    await writeFile(
      requestPath,
      JSON.stringify({
        model_id: current.modelId,
        job_id: job.job_id,
        expected_status: 'RUNNING',
      }),
    );

    await waitForFile(ackPath, 60_000);

    const restartAck = JSON.parse(await readFile(ackPath, 'utf8')) as {
      status: string;
      old_pid: number;
      new_pid: number;
      model_id: string;
      job_id: string;
    };

    expect(restartAck.status).toBe('healthy');
    expect(restartAck.old_pid).toBeGreaterThan(0);
    expect(restartAck.new_pid).toBeGreaterThan(0);
    expect(restartAck.new_pid).not.toBe(restartAck.old_pid);
    expect(restartAck.model_id).toBe(current.modelId);
    expect(restartAck.job_id).toBe(job.job_id);

    await rm(jobGateDirectory, { recursive: true, force: true });

    await page.reload();

    await expect.poll(
      async () => (
        await getGenerationJob(page, current.modelId, job.job_id)
      ).status,
      { timeout: 60_000, intervals: [250, 500, 1000] },
    ).toBe('INTERRUPTED');

    const recoveredJob = await getGenerationJob(
      page,
      current.modelId,
      job.job_id,
    );

    const recoveredCheckpoint = await getGenerationCheckpoint(
      page,
      current.modelId,
      job.job_id,
    );

    expect(recoveredCheckpoint).not.toBeNull();
    expect(getSavedChunkCount(recoveredCheckpoint!)).toBe(chunksBeforeRestart);
    expect(getCheckpointGeneratedRows(recoveredCheckpoint!)).toBe(rowsBeforeRestart);
    expect(recoveredJob.total_generated_rows).toBe(rowsBeforeRestart);

    await expect(
      page.getByRole('button', { name: 'Resume Generation', exact: true }),
    ).toBeEnabled();

    const resumeResponse = page.waitForResponse((response) => (
      response.request().method() === 'POST' &&
      new URL(response.url()).pathname.endsWith(
        `/generation/${job.job_id}/start`,
      ) &&
      response.status() < 500
    ));

    await page.getByRole('button', {
      name: 'Resume Generation',
      exact: true,
    }).click();

    expect((await resumeResponse).status()).toBe(200);

    await expect(
      page.getByText('Generation completed', { exact: true }),
    ).toBeVisible({ timeout: 240_000 });

    const completedJob = await getGenerationJob(
      page,
      current.modelId,
      job.job_id,
    );

    expect(completedJob.status).toBe('COMPLETED');
    expect(completedJob.total_generated_rows).toBe(TARGET_ROWS);

    const finalCheckpoint = await getGenerationCheckpoint(
      page,
      current.modelId,
      job.job_id,
    );

    expect(finalCheckpoint).not.toBeNull();
    expect(getCheckpointGeneratedRows(finalCheckpoint!)).toBe(
      completedJob.total_generated_rows,
    );

    const finalJobs = await listGenerationJobs(page, current.modelId);
    expect(finalJobs.filter((item) => item.job_id === job.job_id)).toHaveLength(1);

    await attachEvidence(
      testInfo,
      'ms30-05-interrupted-job-resumed.json',
      {
        model_id: current.modelId,
        job_id: job.job_id,
        restart: restartAck,
        status_before_restart: interruptedBeforeRestart.status,
        status_after_recovery: recoveredJob.status,
        status_after_resume: completedJob.status,
        rows_before_restart: rowsBeforeRestart,
        rows_after_recovery: recoveredJob.total_generated_rows,
        final_rows: completedJob.total_generated_rows,
        checkpoint_chunks_before_restart: chunksBeforeRestart,
        checkpoint_chunks_after_recovery: getSavedChunkCount(recoveredCheckpoint!),
        checkpoint_rows_after_recovery: getCheckpointGeneratedRows(recoveredCheckpoint!),
        checkpoint_matches_persisted_job:
          getCheckpointGeneratedRows(recoveredCheckpoint!) ===
          recoveredJob.total_generated_rows,
        single_job_preserved: true,
      },
    );
  });


  test('MS30-06: Completed and partially completed jobs expose the correct recovery actions', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();
    const gateRoot = process.env.FORGE_E2E_GENERATION_GATE_DIR;

    expect(
      gateRoot,
      'MS30-06 requires FORGE_E2E_GENERATION_GATE_DIR',
    ).toBeTruthy();
    expect(path.isAbsolute(gateRoot!)).toBe(true);

    // First verify that a completed job cannot be started again.
    await page.goto(generationUrl(current.modelId));

    const completedJob = await createGenerationJob(page, current.modelId);
    expect(completedJob.status).toBe('CREATED');

    await page.goto(generationUrl(current.modelId, completedJob.job_id));

    await expect(
      page.getByRole('button', { name: 'Retry Start', exact: true }),
    ).toBeEnabled();

    await page.getByRole('button', {
      name: 'Retry Start',
      exact: true,
    }).click();

    await expect(
      page.getByText('Generation completed', { exact: true }),
    ).toBeVisible({ timeout: 240_000 });

    const completedState = await getGenerationJob(
      page,
      current.modelId,
      completedJob.job_id,
    );

    expect(completedState.status).toBe('COMPLETED');
    expect(completedState.total_generated_rows).toBe(TARGET_ROWS);

    await expect(
      page.getByRole('button', {
        name: 'Continue to Results',
        exact: true,
      }),
    ).toBeEnabled();

    await expect(
      page.getByRole('button', {
        name: 'Resume Generation',
        exact: true,
      }),
    ).toHaveCount(0);

    const completedStartResponse = await page.context().request.post(
      `${new URL(page.url()).origin}/api/v1/data-models/${current.modelId}/generation/${completedJob.job_id}/start`,
      { headers: await getApiAuthorizationHeaders(page) },
    );

    expect(completedStartResponse.status()).toBe(409);

    const completedStateAfterRejectedStart = await getGenerationJob(
      page,
      current.modelId,
      completedJob.job_id,
    );

    expect(completedStateAfterRejectedStart.status).toBe('COMPLETED');
    expect(completedStateAfterRejectedStart.total_generated_rows).toBe(
      completedState.total_generated_rows,
    );

    // Create an isolated two-entity model for genuine partial recovery.
    let partialModel: Scenario | undefined;
    let jobGateDirectory: string | undefined;

    const partialEntities: GenerationEntityFixture[] = [
      {
        name: 'CompletedRecord',
        description: 'MS30-06 entity finalized before interruption',
        rows: 12,
      },
      {
        name: 'InterruptedRecord',
        description: 'MS30-06 entity interrupted before final chunk',
        rows: 2012,
      },
    ];

    try {
      partialModel = await createScenarioModel(page);
      await finishModelPreparation(page, partialModel, partialEntities);

      const job = await createGenerationJob(page, partialModel.modelId);

      expect(job.status).toBe('CREATED');
      expect(job.total_target_rows).toBe(2024);

      jobGateDirectory = path.join(
        gateRoot!,
        partialModel.modelId,
        job.job_id,
      );

      await mkdir(jobGateDirectory, { recursive: true });
      await writeFile(
        path.join(jobGateDirectory, 'chunk-2.wait'),
        'wait',
      );

      await page.goto(generationUrl(partialModel.modelId, job.job_id));

      await expect(
        page.getByRole('button', {
          name: 'Retry Start',
          exact: true,
        }),
      ).toBeEnabled();

      await page.getByRole('button', {
        name: 'Retry Start',
        exact: true,
      }).click();

      await waitForFile(
        path.join(jobGateDirectory, 'chunk-2.reached'),
        180_000,
      );

      // The gate times out after chunk 2 has been committed.
      await expect.poll(
        async () => (
          await getGenerationJob(page, partialModel!.modelId, job.job_id)
        ).status,
        { timeout: 180_000, intervals: [500, 1000, 2000] },
      ).toBe('PARTIALLY_COMPLETED');

      await page.reload();

      const partialState = await getGenerationJob(
        page,
        partialModel.modelId,
        job.job_id,
      );

      expect(partialState.status).toBe('PARTIALLY_COMPLETED');
      expect(partialState.total_target_rows).toBe(2024);
      expect(partialState.total_generated_rows).toBe(2012);

      const partialCheckpoint = await getGenerationCheckpoint(
        page,
        partialModel.modelId,
        job.job_id,
      );

      expect(partialCheckpoint).not.toBeNull();
      expect(partialCheckpoint!.job_id).toBe(job.job_id);
      expect(partialCheckpoint!.data_model_id).toBe(partialModel.modelId);

      const completedEntityChunks =
        partialCheckpoint!.entities.CompletedRecord?.chunks ?? [];
      const interruptedEntityChunks =
        partialCheckpoint!.entities.InterruptedRecord?.chunks ?? [];

      const completedEntityRows = completedEntityChunks.reduce(
        (total, chunk) => total + chunk.row_count,
        0,
      );

      const interruptedEntityRows = interruptedEntityChunks.reduce(
        (total, chunk) => total + chunk.row_count,
        0,
      );

      expect(completedEntityRows).toBe(12);
      expect(interruptedEntityRows).toBe(2000);
      expect(getCheckpointGeneratedRows(partialCheckpoint!)).toBe(2012);

      for (const entity of Object.values(partialCheckpoint!.entities)) {
        for (const chunk of entity.chunks) {
          expect(chunk.chunk_number).toBeGreaterThan(0);
          expect(chunk.row_count).toBeGreaterThan(0);
          expect(chunk.artifact.sha256).toBeTruthy();
          expect(chunk.artifact.size_bytes).toBeGreaterThan(0);
        }
      }

      // PARTIALLY_COMPLETED intentionally exposes both actions.
      await expect(
        page.getByRole('button', {
          name: 'Resume Generation',
          exact: true,
        }),
      ).toBeEnabled();

      await expect(
        page.getByRole('button', {
          name: 'Continue to Results',
          exact: true,
        }),
      ).toBeEnabled();

      const resumeResponsePromise = page.waitForResponse((response) => (
        response.request().method() === 'POST' &&
        new URL(response.url()).pathname.endsWith(
          `/generation/${job.job_id}/start`,
        )
      ));

      await page.getByRole('button', {
        name: 'Resume Generation',
        exact: true,
      }).click();

      const resumeResponse = await resumeResponsePromise;
      expect(resumeResponse.status()).toBe(200);

      await expect(
        page.getByText('Generation completed', { exact: true }),
      ).toBeVisible({ timeout: 240_000 });

      const finalJob = await getGenerationJob(
        page,
        partialModel.modelId,
        job.job_id,
      );

      expect(finalJob.status).toBe('COMPLETED');
      expect(finalJob.total_target_rows).toBe(2024);
      expect(finalJob.total_generated_rows).toBe(2024);

      const finalCheckpoint = await getGenerationCheckpoint(
        page,
        partialModel.modelId,
        job.job_id,
      );

      expect(finalCheckpoint).not.toBeNull();
      expect(getCheckpointGeneratedRows(finalCheckpoint!)).toBe(2024);

      const finalInterruptedRows = (
        finalCheckpoint!.entities.InterruptedRecord?.chunks ?? []
      ).reduce((total, chunk) => total + chunk.row_count, 0);

      expect(finalInterruptedRows).toBe(2012);

      const finalJobs = await listGenerationJobs(
        page,
        partialModel.modelId,
      );

      expect(
        finalJobs.filter((item) => item.job_id === job.job_id),
      ).toHaveLength(1);

      await attachEvidence(
        testInfo,
        'ms30-06-completed-and-partial-recovery.json',
        {
          completed_job: {
            job_id: completedJob.job_id,
            status: completedState.status,
            rejected_restart_status: completedStartResponse.status(),
            status_after_rejected_restart:
              completedStateAfterRejectedStart.status,
          },
          partial_job: {
            model_id: partialModel.modelId,
            job_id: job.job_id,
            target_rows: 2024,
            status_after_interruption: partialState.status,
            generated_rows_after_interruption:
              partialState.total_generated_rows,
            completed_entity_rows: completedEntityRows,
            interrupted_entity_rows: interruptedEntityRows,
            checkpoint_rows_after_interruption:
              getCheckpointGeneratedRows(partialCheckpoint!),
            status_after_resume: finalJob.status,
            final_generated_rows: finalJob.total_generated_rows,
            final_checkpoint_rows:
              getCheckpointGeneratedRows(finalCheckpoint!),
            single_job_preserved: true,
          },
        },
      );
    } finally {
      if (jobGateDirectory) {
        await rm(jobGateDirectory, { recursive: true, force: true });
      }

      if (partialModel) {
        await deleteModelByName(page, partialModel.modelName);
      }
    }
  });

});
