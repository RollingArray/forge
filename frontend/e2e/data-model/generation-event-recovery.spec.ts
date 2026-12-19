import {
  test,
  expect,
  Browser,
  BrowserContext,
  Page,
  TestInfo,
} from '@playwright/test';
import { randomUUID } from 'node:crypto';
import { access, mkdir, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { getE2EEnvironment } from '../support/e2e-environment';

const ENTITY = 'TestRecord';
const TARGET_ROWS = 10000;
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

let scenarioPage: Page | undefined;

function requireScenarioPage(): Page {
  if (!scenarioPage) {
    throw new Error('MS31 shared browser page was not initialized.');
  }

  return scenarioPage;
}
let scenario: Scenario | undefined;
let createdModelName: string | undefined;

function requireScenario(): Scenario {
  if (!scenario) {
    throw new Error('MS31 shared generation scenario was not initialized.');
  }
  return scenario;
}


interface CapturedSseEvent {
  url: string;
  type: string;
  data: Record<string, unknown>;
}

async function installSseInstrumentation(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const browserWindow = window as typeof window & {
      __forgeSseEvents?: CapturedSseEvent[];
      __forgeSseConnections?: Array<{
        url: string;
        xhr: XMLHttpRequest;
        status: string;
      }>;
      __forgeSseInstrumentationInstalled?: boolean;
    };

    if (browserWindow.__forgeSseInstrumentationInstalled) {
      return;
    }

    browserWindow.__forgeSseInstrumentationInstalled = true;
    browserWindow.__forgeSseEvents = [];
    browserWindow.__forgeSseConnections = [];

    const xhrPrototype = XMLHttpRequest.prototype as any;
    const originalOpen = xhrPrototype.open;
    const originalSend = xhrPrototype.send;

    xhrPrototype.open = function (
      this: XMLHttpRequest,
      method: string,
      url: string,
      ...args: any[]
    ) {
      (this as any).__forgeSseUrl = String(url);
      return originalOpen.call(this, method, url, ...args);
    };

    xhrPrototype.send = function (
      this: XMLHttpRequest,
      ...args: any[]
    ) {
      const xhr = this;
      const url = String((xhr as any).__forgeSseUrl ?? '');

      if (url.includes('/generation/') && url.includes('/events')) {
        const connection = {
          url,
          xhr,
          status: 'ACTIVE',
        };

        browserWindow.__forgeSseConnections?.push(connection);

        xhr.addEventListener('abort', () => {
          connection.status = 'ABORTED';
        });

        xhr.addEventListener('error', () => {
          connection.status = 'ERROR';
        });

        xhr.addEventListener('loadend', () => {
          if (connection.status === 'ACTIVE') {
            connection.status = 'CLOSED';
          }
        });

        const state = {
          processedLength: 0,
          buffer: '',
          eventType: 'message',
          dataLines: [] as string[],
        };

        xhr.addEventListener('progress', () => {
          try {
            const responseText = xhr.responseText ?? '';
            const newText = responseText.slice(state.processedLength);

            state.processedLength = responseText.length;
            state.buffer += newText;

            const lines = state.buffer.split(/\r?\n/);
            state.buffer = lines.pop() ?? '';

            const publishEvent = () => {
              if (state.dataLines.length > 0) {
                const rawData = state.dataLines.join('\n');

                try {
                  const data = JSON.parse(rawData);

                  browserWindow.__forgeSseEvents?.push({
                    url,
                    type: state.eventType,
                    data,
                  });
                } catch {
                  browserWindow.__forgeSseEvents?.push({
                    url,
                    type: state.eventType,
                    data: {
                      parse_error: true,
                      raw: rawData,
                    },
                  });
                }
              }

              state.eventType = 'message';
              state.dataLines = [];
            };

            for (const line of lines) {
              if (line === '') {
                publishEvent();
                continue;
              }

              if (line.startsWith(':')) {
                continue;
              }

              if (line.startsWith('event:')) {
                state.eventType = line.slice(6).trim();
                continue;
              }

              if (line.startsWith('data:')) {
                state.dataLines.push(line.slice(5).trimStart());
              }
            }
          } catch {
            // Instrumentation must never interfere with the application XHR.
          }
        });
      }

      return originalSend.apply(this, args);
    };
  });
}

async function abortGenerationEventStream(
  page: Page,
  jobId: string,
): Promise<{ url: string; status: string } | null> {
  return await page.evaluate((targetJobId) => {
    const browserWindow = window as typeof window & {
      __forgeSseConnections?: Array<{
        url: string;
        xhr: XMLHttpRequest;
        status: string;
      }>;
    };

    const connection = [...(browserWindow.__forgeSseConnections ?? [])]
      .reverse()
      .find((item) => (
        item.url.includes(targetJobId) &&
        item.status === 'ACTIVE' &&
        item.xhr.readyState !== XMLHttpRequest.DONE
      ));

    if (!connection) {
      return null;
    }

    connection.xhr.abort();

    return {
      url: connection.url,
      status: connection.status,
    };
  }, jobId);
}

async function getCapturedSseEvents(
  page: Page,
): Promise<CapturedSseEvent[]> {
  return await page.evaluate(() => {
    const browserWindow = window as typeof window & {
      __forgeSseEvents?: CapturedSseEvent[];
    };

    return browserWindow.__forgeSseEvents ?? [];
  });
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
  const modelName = `FORGE MS31 E2E ${uniqueId}`;

  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();

  await page.locator('.create-dataModel-card').click();

  const dialog = page.getByRole('dialog', { name: 'New Data Model' });
  await expect(dialog).toBeVisible();
  await page.locator('#data-model-name').fill(modelName);
  await page.locator('#data-model-description').fill(
    `MS31 generation lifecycle scenarios ${uniqueId}`,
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
    `${ENTITY},MS31 generation lifecycle test entity,${TARGET_ROWS},FIXED`,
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

  scenarioPage = await setupContext.newPage();
  const page = scenarioPage;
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
      'Cleanup must identify exactly one MS31-owned model before deletion',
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



interface GenerationCheckpoint {
  data_model_id: string;
  job_id: string;
  chunk_size: number;
  specification_hash: string;
  entities: Record<string, {
    target_rows: number;
    chunks: Array<{
      chunk_number: number;
      row_start: number;
      row_count: number;
      artifact: {
        path: string;
        size_bytes: number;
        sha256: string;
      };
      committed_at: string;
    }>;
    finalization: {
      status: string;
      output: unknown;
    };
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

async function pauseGenerationJob(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<GenerationJob> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.post(
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}/pause`,
    {
      headers: await getApiAuthorizationHeaders(page),
      data: {},
    },
  );

  expect(
    response.status(),
    `Pause request failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as GenerationJob;
}

async function startGenerationJob(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<GenerationJob> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.post(
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}/start`,
    {
      headers: await getApiAuthorizationHeaders(page),
      data: {},
    },
  );

  expect(
    response.status(),
    `Resume request failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as GenerationJob;
}

function getSavedChunkCount(
  checkpoint: GenerationCheckpoint,
): number {
  return Object.values(checkpoint.entities).reduce(
    (total, entity) => total + entity.chunks.length,
    0,
  );
}

function getCheckpointGeneratedRows(
  checkpoint: GenerationCheckpoint,
): number {
  return Object.values(checkpoint.entities).reduce(
    (total, entity) => total + entity.chunks.reduce(
      (entityTotal, chunk) => entityTotal + chunk.row_count,
      0,
    ),
    0,
  );
}

let generationJob: GenerationJob | undefined;
let firstCheckpoint: GenerationCheckpoint | undefined;
let initialSavedChunks = 0;
let rowsAtDisconnect = 0;
let abortedEventRequests = 0;
let pausedCheckpoint: GenerationCheckpoint | undefined;
let pausedSavedChunks = 0;
let resumedCheckpoint: GenerationCheckpoint | undefined;

function requireGenerationJob(): GenerationJob {
  if (!generationJob) {
    throw new Error('MS31-01 did not create the shared generation job.');
  }
  return generationJob;
}

function requirePausedCheckpoint(): GenerationCheckpoint {
  if (!pausedCheckpoint) {
    throw new Error('MS31-03 did not capture the paused checkpoint.');
  }
  return pausedCheckpoint;
}

test.describe('MS31 - Generation event stream and recovery', () => {
  test.describe.configure({
    mode: 'serial',
    timeout: 600_000,
  });

  test.beforeAll(async ({ browser }) => {
    await prepareModel(browser);
  });

  test.afterAll(async () => {
    try {
      await deleteScenarioModel();
    } finally {
      await setupContext?.close();
      scenarioPage = undefined;
      setupContext = undefined;
    }
  });

  test(
    'MS31-01: Connect to a running generation job and receive its current state',
    async ({}, testInfo) => {
      const page = requireScenarioPage();
      const current = requireScenario();

      const configuredGateRoot =
        process.env.FORGE_E2E_GENERATION_GATE_DIR;

      expect(configuredGateRoot).toBeTruthy();
      expect(path.isAbsolute(configuredGateRoot!)).toBe(true);

      await installSseInstrumentation(page);
      await page.goto(generationUrl(current.modelId));

      const createdJob = await createGenerationJob(page, current.modelId);
      generationJob = createdJob;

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

      try {
        await page.goto(generationUrl(current.modelId, createdJob.job_id));

        const retryStartButton = page.getByRole('button', {
          name: 'Retry Start',
          exact: true,
        });

        await expect(retryStartButton).toBeVisible();
        await retryStartButton.click();

        // Wait until the backend reaches the first committed chunk boundary.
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

        const startedJob = await getGenerationJob(
          page,
          current.modelId,
          createdJob.job_id,
        );

        expect(startedJob.job_id).toBe(createdJob.job_id);
        expect(startedJob.status).toBe('RUNNING');
        expect(startedJob.total_generated_rows).toBeGreaterThan(0);

        generationJob = startedJob;

        await expect.poll(
          async () => {
            const events = await getCapturedSseEvents(page);
            return events.some((event) => (
              event.type === 'JOB_SNAPSHOT' &&
              event.url.includes(createdJob.job_id)
            ));
          },
          { timeout: 30_000, intervals: [250, 500, 1000] },
        ).toBe(true);

        await attachEvidence(
          testInfo,
          'ms31-01-generation-connection.json',
          {
            model_id: current.modelId,
            job_id: createdJob.job_id,
            initial_status: createdJob.status,
            connected_status: startedJob.status,
            target_rows: startedJob.total_target_rows,
            generated_rows_at_observation: startedJob.total_generated_rows,
            snapshot_received: true,
            backend_gate_reached: true,
          },
        );
      } finally {
        // Always release the backend worker, including on assertion failure.
        await writeFile(releaseMarker, 'release');
      }
    },
  );

  test(
    'MS31-02: Receive CHUNK_COMMITTED events and update generation progress in the UI',
    async ({}, testInfo) => {
      const page = requireScenarioPage();
      const current = requireScenario();
      const job = requireGenerationJob();

      // MS31-01 established the stream on this shared page.
      // Do not navigate or reset instrumentation: that would discard
      // the events emitted while generation was running.
      await expect.poll(
        async () => {
          const events = await getCapturedSseEvents(page);
          return events.some((event) => (
            event.type === 'CHUNK_COMMITTED' &&
            event.url.includes(job.job_id)
          ));
        },
        { timeout: 30_000, intervals: [50, 100, 250, 500] },
      ).toBe(true);

      const events = await getCapturedSseEvents(page);
      const committedEvent = events.find((event) => (
        event.type === 'CHUNK_COMMITTED' &&
        event.url.includes(job.job_id)
      ));

      expect(committedEvent).toBeDefined();
      expect(committedEvent!.data.entity_name).toBe(ENTITY);
      expect(Number(committedEvent!.data.chunk_number)).toBeGreaterThan(0);
      expect(
        Number(committedEvent!.data.entity_generated_rows),
      ).toBeGreaterThan(0);

      const entityRowCount = page.locator(
        'app-entity-generation-progress .entity-row-count',
      ).first();

      await expect(entityRowCount).toBeVisible();
      await expect(entityRowCount).not.toContainText(/^0\s*\//, {
        timeout: 60_000,
      });

      firstCheckpoint = (
        await getGenerationCheckpoint(page, current.modelId, job.job_id)
      ) ?? undefined;

      expect(firstCheckpoint).toBeDefined();
      expect(firstCheckpoint!.job_id).toBe(job.job_id);
      expect(firstCheckpoint!.data_model_id).toBe(current.modelId);

      initialSavedChunks = getSavedChunkCount(firstCheckpoint!);
      expect(initialSavedChunks).toBeGreaterThan(0);

      const savedBatches = page.locator(
        'app-generation-checkpoint .checkpoint-item',
      ).filter({ hasText: 'Saved batches' }).locator('strong');

      await expect(savedBatches).toHaveText(
        String(initialSavedChunks),
        { timeout: 30_000 },
      );

      await attachEvidence(
        testInfo,
        'ms31-02-generation-event-delivery.json',
        {
          model_id: current.modelId,
          job_id: job.job_id,
          event_type: committedEvent!.type,
          event_url: committedEvent!.url,
          event_data: committedEvent!.data,
          entity_progress_text: await entityRowCount.innerText(),
          checkpoint_chunks: initialSavedChunks,
          checkpoint_generated_rows: getCheckpointGeneratedRows(firstCheckpoint!),
        },
      );
    },
  );

  test(
    'MS31-03: Backend generation continues after the browser event stream disconnects',
    async ({}, testInfo) => {
      const page = requireScenarioPage();
      const current = requireScenario();

      const configuredGateRoot = process.env.FORGE_E2E_GENERATION_GATE_DIR;
      expect(configuredGateRoot).toBeTruthy();
      expect(path.isAbsolute(configuredGateRoot!)).toBe(true);

      // MS31-03 owns a fresh job. MS31-01/02 retain their original job.
      await page.goto(generationUrl(current.modelId));
      const createdJob = await createGenerationJob(page, current.modelId);
      generationJob = createdJob;

      expect(createdJob.status).toBe('CREATED');
      expect(createdJob.total_target_rows).toBe(TARGET_ROWS);

      rowsAtDisconnect = createdJob.total_generated_rows;
      expect(rowsAtDisconnect).toBe(0);
      initialSavedChunks = 0;
      abortedEventRequests = 0;
      pausedCheckpoint = undefined;
      pausedSavedChunks = 0;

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

      // Block event-stream requests for this job.
      await page.route('**/generation/*/events', async (route) => {
        if (route.request().url().includes(createdJob.job_id)) {
          abortedEventRequests += 1;
          await route.abort();
          return;
        }
        await route.continue();
      });

      try {
        await page.goto(generationUrl(current.modelId, createdJob.job_id));

        const retryStartButton = page.getByRole('button', {
          name: 'Retry Start',
          exact: true,
        });
        await expect(retryStartButton).toBeVisible();
        await retryStartButton.click();

        await expect.poll(
          () => abortedEventRequests,
          { timeout: 30_000, intervals: [100, 250, 500] },
        ).toBeGreaterThan(0);

        // Wait until the backend has committed chunk 1 and saved its job
        // projection, but has not yet published CHUNK_COMMITTED.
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

        const gatedJob = await getGenerationJob(
          page,
          current.modelId,
          createdJob.job_id,
        );

        expect(gatedJob.status).toBe('RUNNING');
        expect(gatedJob.total_generated_rows).toBeGreaterThan(rowsAtDisconnect);

        const gatedCheckpoint = await getGenerationCheckpoint(
          page,
          current.modelId,
          createdJob.job_id,
        );
        expect(gatedCheckpoint).not.toBeNull();
        expect(getSavedChunkCount(gatedCheckpoint!)).toBeGreaterThan(0);
        expect(getCheckpointGeneratedRows(gatedCheckpoint!)).toBe(
          gatedJob.total_generated_rows,
        );

        // Request pause while the worker is held at the committed boundary.
        await pauseGenerationJob(page, current.modelId, createdJob.job_id);
      } finally {
        // Always release the backend, including on assertion or API failure.
        try {
          await writeFile(releaseMarker, 'release');
        } finally {
          await page.unroute('**/generation/*/events');
        }
      }

      await expect.poll(
        async () => (
          await getGenerationJob(page, current.modelId, createdJob.job_id)
        ).status,
        { timeout: 120_000, intervals: [250, 500, 1000] },
      ).toBe('PAUSED');

      const pausedJob = await getGenerationJob(
        page,
        current.modelId,
        createdJob.job_id,
      );

      expect(pausedJob.status).toBe('PAUSED');
      expect(pausedJob.total_generated_rows).toBeGreaterThan(rowsAtDisconnect);

      generationJob = pausedJob;

      pausedCheckpoint = (
        await getGenerationCheckpoint(page, current.modelId, createdJob.job_id)
      ) ?? undefined;

      expect(pausedCheckpoint).toBeDefined();
      expect(pausedCheckpoint!.job_id).toBe(createdJob.job_id);

      pausedSavedChunks = getSavedChunkCount(pausedCheckpoint!);
      expect(pausedSavedChunks).toBeGreaterThan(initialSavedChunks);

      const entityCheckpoint = pausedCheckpoint!.entities[ENTITY];
      expect(entityCheckpoint).toBeDefined();
      expect(entityCheckpoint.chunks.length).toBeGreaterThan(0);

      for (const chunk of entityCheckpoint.chunks) {
        expect(chunk.chunk_number).toBeGreaterThan(0);
        expect(chunk.row_count).toBeGreaterThan(0);
        expect(chunk.artifact.sha256).toBeTruthy();
        expect(chunk.artifact.size_bytes).toBeGreaterThan(0);
      }

      await attachEvidence(
        testInfo,
        'ms31-03-generation-continues-after-disconnect.json',
        {
          model_id: current.modelId,
          job_id: createdJob.job_id,
          aborted_event_requests: abortedEventRequests,
          event_stream_disconnected_before_chunk_publication: true,
          backend_gate_reached: true,
          rows_at_disconnect: rowsAtDisconnect,
          rows_after_disconnect: pausedJob.total_generated_rows,
          paused_status: pausedJob.status,
          checkpoint_chunks_before_disconnect: initialSavedChunks,
          checkpoint_chunks_after_disconnect: pausedSavedChunks,
          paused_entity_checkpoint: entityCheckpoint,
        },
      );

      await rm(gateDirectory, { recursive: true, force: true });
    },
  );

  test(
    'MS31-04: Reconnect to the paused job and recover its persisted execution state',
    async ({}, testInfo) => {
      const page = requireScenarioPage();
      const current = requireScenario();
      const job = requireGenerationJob();
      const checkpoint = requirePausedCheckpoint();

      await installSseInstrumentation(page);
      await page.goto(generationUrl(current.modelId, job.job_id));

      await expect(
        page.getByText('Ready to recover', { exact: true }),
      ).toBeVisible({ timeout: 60_000 });

      const savedBatches = page.locator(
        'app-generation-checkpoint .checkpoint-item',
      ).filter({ hasText: 'Saved batches' }).locator('strong');

      await expect(savedBatches).toHaveText(String(pausedSavedChunks));

      await expect(
        page.locator('app-generation-checkpoint .technical-details'),
      ).toContainText(job.job_id);

      const recoveredCheckpoint = await getGenerationCheckpoint(
        page,
        current.modelId,
        job.job_id,
      );

      expect(recoveredCheckpoint).not.toBeNull();
      expect(getSavedChunkCount(recoveredCheckpoint!)).toBe(pausedSavedChunks);
      expect(getCheckpointGeneratedRows(recoveredCheckpoint!)).toBe(
        getCheckpointGeneratedRows(checkpoint),
      );

      const configuredGateRoot =
        process.env.FORGE_E2E_GENERATION_GATE_DIR;

      expect(configuredGateRoot).toBeTruthy();
      expect(path.isAbsolute(configuredGateRoot!)).toBe(true);

      const gateDirectory = path.join(
        configuredGateRoot!,
        current.modelId,
        job.job_id,
      );

      await mkdir(gateDirectory, { recursive: true });

      const waitMarker = path.join(gateDirectory, 'chunk-2.wait');
      const reachedMarker = path.join(gateDirectory, 'chunk-2.reached');
      const releaseMarker = path.join(gateDirectory, 'chunk-2.release');

      // Hold resumed execution at chunk 2 so the browser has time to
      // reload and establish a fresh SSE connection.
      await writeFile(waitMarker, '');

      let resumedJob: GenerationJob | undefined;

      try {
        resumedJob = await startGenerationJob(
          page,
          current.modelId,
          job.job_id,
        );

        expect(resumedJob.job_id).toBe(job.job_id);
        expect(resumedJob.data_model_id).toBe(current.modelId);
        expect(
          ['PREPARING', 'RUNNING'],
          'Resume should be accepted and enter an active execution state',
        ).toContain(resumedJob.status);

        // The backend persists chunk 2, then blocks before publishing its
        // completion event. The job therefore remains active during reload.
        await expect.poll(
          async () => {
            try {
              await access(reachedMarker);
              return true;
            } catch {
              return false;
            }
          },
          { timeout: 45_000, intervals: [50, 100, 250, 500] },
        ).toBe(true);

        const gatedJob = await getGenerationJob(
          page,
          current.modelId,
          job.job_id,
        );

        expect(gatedJob.status).toBe('RUNNING');

        await page.reload();

        await expect.poll(
          async () => {
            const events = await getCapturedSseEvents(page);
            return events.some((event) => (
              event.type === 'JOB_SNAPSHOT' &&
              event.url.includes(job.job_id)
            ));
          },
          { timeout: 30_000, intervals: [250, 500, 1000] },
        ).toBe(true);
      } finally {
        // Never leave the backend worker blocked, even if an assertion fails.
        await writeFile(releaseMarker, 'release');
      }

      await attachEvidence(
        testInfo,
        'ms31-04-generation-reconnect-recovery.json',
        {
          model_id: current.modelId,
          job_id: job.job_id,
          recovered_status_before_resume: 'PAUSED',
          recovered_checkpoint_chunks: getSavedChunkCount(recoveredCheckpoint!),
          recovered_checkpoint_rows: getCheckpointGeneratedRows(recoveredCheckpoint!),
          resumed_status: resumedJob.status,
          resumed_snapshot_received: true,
        },
      );
    },
  );

  test(
    'MS31-05: Verify the recovered checkpoint against persisted generation state',
    async ({}, testInfo) => {
      const page = requireScenarioPage();
      const current = requireScenario();
      const job = requireGenerationJob();
      const checkpointAtPause = requirePausedCheckpoint();

      await page.goto(generationUrl(current.modelId, job.job_id));

      await expect.poll(
        async () => {
          const checkpoint = await getGenerationCheckpoint(
            page,
            current.modelId,
            job.job_id,
          );

          return checkpoint ? getSavedChunkCount(checkpoint) : 0;
        },
        { timeout: 180_000, intervals: [250, 500, 1000] },
      ).toBeGreaterThan(pausedSavedChunks);

      resumedCheckpoint = (
        await getGenerationCheckpoint(page, current.modelId, job.job_id)
      ) ?? undefined;

      expect(resumedCheckpoint).toBeDefined();
      expect(resumedCheckpoint!.job_id).toBe(job.job_id);
      expect(resumedCheckpoint!.data_model_id).toBe(current.modelId);

      const persistedJob = await getGenerationJob(
        page,
        current.modelId,
        job.job_id,
      );

      const checkpointRows = getCheckpointGeneratedRows(resumedCheckpoint!);
      const checkpointChunks = getSavedChunkCount(resumedCheckpoint!);

      expect(checkpointChunks).toBeGreaterThan(pausedSavedChunks);
      expect(checkpointRows).toBeGreaterThan(
        getCheckpointGeneratedRows(checkpointAtPause),
      );
      expect(checkpointRows).toBe(persistedJob.total_generated_rows);

      const entityCheckpoint = resumedCheckpoint!.entities[ENTITY];
      expect(entityCheckpoint).toBeDefined();

      for (const chunk of entityCheckpoint.chunks) {
        expect(chunk.chunk_number).toBeGreaterThan(0);
        expect(chunk.row_count).toBeGreaterThan(0);
        expect(chunk.artifact.sha256).toBeTruthy();
        expect(chunk.artifact.size_bytes).toBeGreaterThan(0);
      }

      await attachEvidence(
        testInfo,
        'ms31-05-checkpoint-persisted-state-consistency.json',
        {
          model_id: current.modelId,
          job_id: job.job_id,
          paused_checkpoint_chunks: pausedSavedChunks,
          resumed_checkpoint_chunks: checkpointChunks,
          paused_checkpoint_rows: getCheckpointGeneratedRows(checkpointAtPause),
          resumed_checkpoint_rows: checkpointRows,
          persisted_job_generated_rows: persistedJob.total_generated_rows,
          persisted_job_status: persistedJob.status,
          checkpoint_matches_persisted_job: (
            checkpointRows === persistedJob.total_generated_rows
          ),
          entity_checkpoint: entityCheckpoint,
        },
      );

      if (persistedJob.status === 'RUNNING') {
        await pauseGenerationJob(page, current.modelId, job.job_id);

        await expect.poll(
          async () => (
            await getGenerationJob(page, current.modelId, job.job_id)
          ).status,
          { timeout: 120_000, intervals: [250, 500, 1000] },
        ).toBe('PAUSED');
      }

      // Keep the release marker present until the backend has had time
      // to observe it and finish the resumed execution.
      const configuredGateRoot =
        process.env.FORGE_E2E_GENERATION_GATE_DIR;

      if (configuredGateRoot) {
        const gateDirectory = path.join(
          configuredGateRoot,
          current.modelId,
          job.job_id,
        );

        await rm(gateDirectory, { recursive: true, force: true });
      }
    },
  );

  test(
    'MS31-06: Switching jobs isolates active event streams and execution state',
    async ({}, testInfo) => {
      const page = requireScenarioPage();
      const current = requireScenario();
      const configuredGateRoot =
        process.env.FORGE_E2E_GENERATION_GATE_DIR;

      expect(configuredGateRoot).toBeTruthy();
      expect(path.isAbsolute(configuredGateRoot!)).toBe(true);

      let jobA: GenerationJob | undefined;
      let jobB: GenerationJob | undefined;
      const gateDirectories: string[] = [];
      const releaseMarkers: string[] = [];

      const waitForMarker = async (marker: string): Promise<void> => {
        await expect.poll(
          async () => {
            try {
              await access(marker);
              return true;
            } catch {
              return false;
            }
          },
          { timeout: 45_000, intervals: [50, 100, 250, 500] },
        ).toBe(true);
      };

      const connectionStatus = async (
        jobId: string,
      ): Promise<string | null> => page.evaluate((targetJobId) => {
        const browserWindow = window as typeof window & {
          __forgeSseConnections?: Array<{
            url: string;
            status: string;
          }>;
        };

        return [...(browserWindow.__forgeSseConnections ?? [])]
          .reverse()
          .find((connection) => connection.url.includes(targetJobId))
          ?.status ?? null;
      }, jobId);

      const eventCount = async (
        jobId: string,
        eventType?: string,
      ): Promise<number> => {
        const events = await getCapturedSseEvents(page);
        return events.filter((event) => (
          event.url.includes(jobId) &&
          (!eventType || event.type === eventType)
        )).length;
      };

      const expectCheckpointJob = async (
        jobId: string,
      ): Promise<void> => {
        const details = page.locator(
          'app-generation-checkpoint details.technical-details',
        );

        await expect(details).toBeVisible();

        const isOpen = await details.evaluate(
          (element: HTMLDetailsElement) => element.open,
        );

        if (!isOpen) {
          await details.locator('summary').click();
        }

        await expect(
          details.locator('.checkpoint-hash').last(),
        ).toHaveText(jobId);
      };

      const navigateWithinDocument = async (
        jobId: string,
      ): Promise<void> => {
        const previousTimeOrigin = await page.evaluate(
          () => performance.timeOrigin,
        );

        const targetUrl = generationUrl(current.modelId, jobId);

        await page.evaluate((url) => {
          window.history.pushState({}, '', url);
          window.dispatchEvent(
            new PopStateEvent('popstate', {
              state: window.history.state,
            }),
          );
        }, targetUrl);

        await expect(page).toHaveURL(
          new RegExp(
            `/workspace/${current.modelId}/data-model/generate/${jobId}$`,
          ),
        );

        expect(
          await page.evaluate(() => performance.timeOrigin),
          'Switching generation jobs must not reload the browser document',
        ).toBe(previousTimeOrigin);
      };

      try {
        await installSseInstrumentation(page);
        await page.goto(generationUrl(current.modelId));

        jobA = await createGenerationJob(page, current.modelId);
        jobB = await createGenerationJob(page, current.modelId);

        expect(jobA.job_id).not.toBe(jobB.job_id);
        expect(jobA.status).toBe('CREATED');
        expect(jobB.status).toBe('CREATED');

        const gateA = path.join(
          configuredGateRoot!,
          current.modelId,
          jobA.job_id,
        );
        const gateB = path.join(
          configuredGateRoot!,
          current.modelId,
          jobB.job_id,
        );

        gateDirectories.push(gateA, gateB);
        await mkdir(gateA, { recursive: true });
        await mkdir(gateB, { recursive: true });

        const aChunk1Wait = path.join(gateA, 'chunk-1.wait');
        const aChunk1Release = path.join(gateA, 'chunk-1.release');
        const aChunk2Wait = path.join(gateA, 'chunk-2.wait');
        const aChunk2Release = path.join(gateA, 'chunk-2.release');

        const bChunk1Wait = path.join(gateB, 'chunk-1.wait');
        const bChunk1Release = path.join(gateB, 'chunk-1.release');
        const bChunk2Wait = path.join(gateB, 'chunk-2.wait');
        const bChunk2Release = path.join(gateB, 'chunk-2.release');

        releaseMarkers.push(
          aChunk1Release,
          aChunk2Release,
          bChunk1Release,
          bChunk2Release,
        );

        // Install both chunk boundaries before either worker starts.
        await Promise.all([
          writeFile(aChunk1Wait, ''),
          writeFile(aChunk2Wait, ''),
          writeFile(bChunk1Wait, ''),
          writeFile(bChunk2Wait, ''),
        ]);

        // Start Job A and hold it after its first committed chunk.
        await page.goto(generationUrl(current.modelId, jobA.job_id));

        const retryStartA = page.getByRole('button', {
          name: 'Retry Start',
          exact: true,
        });
        await expect(retryStartA).toBeVisible();
        await retryStartA.click();

        await waitForMarker(path.join(gateA, 'chunk-1.reached'));

        await expect.poll(
          () => connectionStatus(jobA!.job_id),
          { timeout: 30_000, intervals: [100, 250, 500] },
        ).toBe('ACTIVE');

        await expect.poll(
          () => eventCount(jobA!.job_id),
          { timeout: 30_000, intervals: [100, 250, 500] },
        ).toBeGreaterThan(0);

        // Switch to Job B without a document reload. The store must
        // invalidate Job A's context and disconnect its event stream.
        await navigateWithinDocument(jobB.job_id);

        await expect.poll(
          () => connectionStatus(jobA!.job_id),
          { timeout: 30_000, intervals: [100, 250, 500] },
        ).toBe('ABORTED');

        const retryStartB = page.getByRole('button', {
          name: 'Retry Start',
          exact: true,
        });
        await expect(retryStartB).toBeVisible();
        await retryStartB.click();

        await waitForMarker(path.join(gateB, 'chunk-1.reached'));

        await expect.poll(
          () => connectionStatus(jobB!.job_id),
          { timeout: 30_000, intervals: [100, 250, 500] },
        ).toBe('ACTIVE');

        await expectCheckpointJob(jobB.job_id);

        // Job A now commits its first chunk while the browser is listening
        // to Job B. Its second chunk is held so the state remains inspectable.
        const aEventsBeforeRelease = await eventCount(jobA.job_id);

        await writeFile(aChunk1Release, 'release');
        await waitForMarker(path.join(gateA, 'chunk-2.reached'));

        const jobAAfterFirstChunk = await getGenerationJob(
          page,
          current.modelId,
          jobA.job_id,
        );

        expect(jobAAfterFirstChunk.status).toBe('RUNNING');
        expect(jobAAfterFirstChunk.total_generated_rows).toBeGreaterThan(0);

        expect(
          await eventCount(jobA.job_id),
          'Job A must not publish events into the browser after its stream is disconnected',
        ).toBe(aEventsBeforeRelease);

        // Job B's own first chunk must still update its active event stream.
        await writeFile(bChunk1Release, 'release');
        await waitForMarker(path.join(gateB, 'chunk-2.reached'));

        await expect.poll(
          () => eventCount(jobB!.job_id, 'CHUNK_COMMITTED'),
          { timeout: 30_000, intervals: [100, 250, 500] },
        ).toBeGreaterThan(0);

        await expectCheckpointJob(jobB.job_id);

        const jobBCheckpoint = await getGenerationCheckpoint(
          page,
          current.modelId,
          jobB.job_id,
        );

        expect(jobBCheckpoint).not.toBeNull();
        expect(jobBCheckpoint!.job_id).toBe(jobB.job_id);

        // Switch back to Job A. The B stream must be aborted, and a fresh
        // A stream must be established against A's persisted state.
        await navigateWithinDocument(jobA.job_id);

        await expect.poll(
          () => connectionStatus(jobB!.job_id),
          { timeout: 30_000, intervals: [100, 250, 500] },
        ).toBe('ABORTED');

        await expect.poll(
          () => connectionStatus(jobA!.job_id),
          { timeout: 30_000, intervals: [100, 250, 500] },
        ).toBe('ACTIVE');

        await expectCheckpointJob(jobA.job_id);

        const jobACheckpoint = await getGenerationCheckpoint(
          page,
          current.modelId,
          jobA.job_id,
        );

        expect(jobACheckpoint).not.toBeNull();
        expect(jobACheckpoint!.job_id).toBe(jobA.job_id);

        // Release Job B's second chunk while Job A is now the active route.
        // Pause B at the gate so its worker cannot run beyond this boundary.
        const bEventsBeforeRelease = await eventCount(jobB.job_id);

        await pauseGenerationJob(page, current.modelId, jobB.job_id);
        await writeFile(bChunk2Release, 'release');

        await expect.poll(
          async () => (
            await getGenerationJob(page, current.modelId, jobB!.job_id)
          ).status,
          { timeout: 60_000, intervals: [250, 500, 1000] },
        ).toBe('PAUSED');

        expect(
          await eventCount(jobB.job_id),
          'Job B must not publish events into Job A’s active browser context',
        ).toBe(bEventsBeforeRelease);

        // Job A is still the active route. Its own second-chunk event should
        // arrive, proving that the replacement stream remains functional.
        const aChunkEventsBeforeRelease = await eventCount(
          jobA.job_id,
          'CHUNK_COMMITTED',
        );

        await pauseGenerationJob(page, current.modelId, jobA.job_id);
        await writeFile(aChunk2Release, 'release');

        await expect.poll(
          async () => (
            await getGenerationJob(page, current.modelId, jobA!.job_id)
          ).status,
          { timeout: 60_000, intervals: [250, 500, 1000] },
        ).toBe('PAUSED');

        await expect.poll(
          () => eventCount(jobA!.job_id, 'CHUNK_COMMITTED'),
          { timeout: 30_000, intervals: [100, 250, 500] },
        ).toBeGreaterThan(aChunkEventsBeforeRelease);

        const persistedJobA = await getGenerationJob(
          page,
          current.modelId,
          jobA.job_id,
        );
        const persistedJobB = await getGenerationJob(
          page,
          current.modelId,
          jobB.job_id,
        );

        const persistedCheckpointA = await getGenerationCheckpoint(
          page,
          current.modelId,
          jobA.job_id,
        );
        const persistedCheckpointB = await getGenerationCheckpoint(
          page,
          current.modelId,
          jobB.job_id,
        );

        expect(persistedJobA.status).toBe('PAUSED');
        expect(persistedJobB.status).toBe('PAUSED');
        expect(persistedCheckpointA?.job_id).toBe(jobA.job_id);
        expect(persistedCheckpointB?.job_id).toBe(jobB.job_id);
        expect(persistedCheckpointA?.job_id).not.toBe(
          persistedCheckpointB?.job_id,
        );

        // Restore B once more and verify the visible checkpoint identity.
        await navigateWithinDocument(jobB.job_id);
        await expectCheckpointJob(jobB.job_id);

        await attachEvidence(
          testInfo,
          'ms31-06-generation-job-event-stream-isolation.json',
          {
            model_id: current.modelId,
            job_a_id: jobA.job_id,
            job_b_id: jobB.job_id,
            same_document_route_switches: true,
            job_a_stream_aborted_on_switch_to_b: true,
            job_b_stream_aborted_on_switch_to_a: true,
            job_a_backend_progressed_while_b_was_active: (
              jobAAfterFirstChunk.total_generated_rows > 0
            ),
            job_a_events_not_delivered_to_b_context: true,
            job_b_events_not_delivered_to_a_context: true,
            job_a_own_event_stream_reconnected: true,
            job_a_final_status: persistedJobA.status,
            job_b_final_status: persistedJobB.status,
            job_a_checkpoint_id: persistedCheckpointA!.job_id,
            job_b_checkpoint_id: persistedCheckpointB!.job_id,
            job_a_generated_rows: persistedJobA.total_generated_rows,
            job_b_generated_rows: persistedJobB.total_generated_rows,
            job_a_checkpoint_rows: getCheckpointGeneratedRows(
              persistedCheckpointA!,
            ),
            job_b_checkpoint_rows: getCheckpointGeneratedRows(
              persistedCheckpointB!,
            ),
          },
        );
      } finally {
        // Never leave a worker blocked if an assertion or API call fails.
        for (const job of [jobA, jobB]) {
          if (!job) continue;

          try {
            const latest = await getGenerationJob(
              page,
              current.modelId,
              job.job_id,
            );

            if (latest.status === 'RUNNING') {
              await pauseGenerationJob(
                page,
                current.modelId,
                job.job_id,
              );
            }
          } catch {
            // Continue releasing all gates even if cleanup cannot pause a job.
          }
        }

        for (const marker of releaseMarkers) {
          try {
            await writeFile(marker, 'release');
          } catch {
            // A marker may not have been created if setup failed early.
          }
        }

        // Do not remove gate directories until both workers are confirmed
        // inactive. API errors are retried, never interpreted as completion.
        let allWorkersStopped = true;

        for (const job of [jobA, jobB]) {
          if (!job) continue;

          const deadline = Date.now() + 60_000;
          let workerStopped = false;

          while (Date.now() < deadline) {
            try {
              const latest = await getGenerationJob(
                page,
                current.modelId,
                job.job_id,
              );

              if (!['PREPARING', 'QUEUED', 'RUNNING'].includes(latest.status)) {
                workerStopped = true;
                break;
              }
            } catch {
              // Retry transient API errors until the cleanup deadline.
            }

            await new Promise((resolve) => setTimeout(resolve, 250));
          }

          if (!workerStopped) {
            allWorkersStopped = false;
          }
        }

        if (!allWorkersStopped) {
          throw new Error(
            'MS31-06 cleanup could not confirm that all generation workers stopped. ' +
            'Gate directories were preserved to avoid disrupting active workers.',
          );
        }

        for (const directory of gateDirectories) {
          await rm(directory, { recursive: true, force: true });
        }
      }
    },
  );

});
