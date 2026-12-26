/**
 * MS16 - Entity AI Assistance E2E
 * Verify entity AI proposal lifecycle with isolated models and deterministic AI responses.
 */
import { test, expect, Browser, BrowserContext, Page } from '@playwright/test';
import { randomUUID } from 'node:crypto';
import { getE2EEnvironment } from '../support/e2e-environment';

const environment = getE2EEnvironment('development');
const PROPOSAL_PATH = '/api/v1/ai/entities/propose';
const ACTIVITY_PATH = '/api/v1/ai/proposals/activity';
const CUSTOMER_PROMPT =
  'Create a CUSTOMER entity representing enterprise customers with 50,000 records.';

interface Scenario {
  modelId: string;
  modelName: string;
}

interface EntityProposal {
  proposal_id: string;
  name: string;
  description: string;
  population: number;
  reasoning: string;
}

let setupContext: BrowserContext | undefined;
let scenario: Scenario | undefined;
let createdModelName: string | undefined;

function requireScenario(): Scenario {
  if (!scenario) throw new Error('MS16 entity AI scenario was not initialized.');
  return scenario;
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

async function createScenarioModel(page: Page): Promise<Scenario> {
  const uniqueId = `${Date.now()}-${randomUUID().slice(0, 8)}`;
  const modelName = `FORGE MS16 E2E ${uniqueId}`;

  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();
  await page.locator('.create-dataModel-card').click();

  const dialog = page.getByRole('dialog', { name: 'New Data Model' });
  await expect(dialog).toBeVisible();
  await page.locator('#data-model-name').fill(modelName);
  await page.locator('#data-model-description').fill(
    `MS16 entity AI assistance scenario ${uniqueId}`,
  );

  const saveButton = dialog.locator('button.save-button');
  await expect(saveButton).toBeEnabled();
  await saveButton.click();

  await expect(page).toHaveURL(/\/workspace\/[^/]+\/model-studio$/, {
    timeout: 30_000,
  });
  const match = page.url().match(/\/workspace\/([^/]+)\/model-studio$/);
  expect(match, 'Expected model ID in Model Studio URL').not.toBeNull();

  return { modelId: match![1], modelName };
}

async function prepareScenario(browser: Browser): Promise<void> {
  setupContext = await browser.newContext({
    baseURL: environment.frontendBaseURL,
    storageState: environment.authStatePath,
  });
  const setupPage = await setupContext.newPage();
  const model = await createScenarioModel(setupPage);
  createdModelName = model.modelName;
  scenario = model;
}

async function deleteScenarioModel(): Promise<void> {
  if (!setupContext || !createdModelName) return;
  const page = await setupContext.newPage();

  try {
    await page.goto('/workspace');
    await expect(page.locator('app-workspace')).toBeVisible();

    const card = page.locator('.dataModel-card').filter({
      has: page.getByRole('heading', { name: createdModelName, exact: true }),
    });
    const count = await card.count();
    if (count === 0) return;

    expect(
      count,
      'Cleanup must identify exactly one MS16-owned model before deletion',
    ).toBe(1);

    const actionsButton = card.getByRole('button', { name: 'Data Model actions' });
    await actionsButton.click({ timeout: 8_000 });
    await expect(actionsButton).toHaveAttribute('aria-expanded', 'true', {
      timeout: 5_000,
    });

    const menu = card.getByRole('menu');
    await expect(menu).toBeVisible({ timeout: 5_000 });
    await menu.getByRole('menuitem', { name: /Edit/ }).click({ timeout: 8_000 });

    const editDialog = page.getByRole('dialog', { name: 'Edit Data Model' });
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

async function openEntityDialog(page: Page, modelId: string) {
  await page.goto(`/workspace/${modelId}/model-studio`);
  await expect(page).toHaveURL(new RegExp(`/workspace/${modelId}/model-studio$`));
  await page.locator('app-specification-entry-panel')
    .getByRole('button', { name: /Add Entity/ }).click();

  const dialog = page.getByRole('dialog', { name: 'Add Entity', exact: true });
  await expect(dialog).toBeVisible();
  return dialog;
}

async function mockProposal(page: Page, value: EntityProposal): Promise<void> {
  await page.route(`**${PROPOSAL_PATH}`, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(value),
    });
  });
}

function promptEditor(page: Page) {
  return page.locator(
    'app-ai-assist-panel textarea[aria-label="Describe what you want FORGE AI to propose"]',
  );
}

function generateButton(page: Page) {
  return page.getByRole('button', { name: 'Generate with FORGE AI', exact: true });
}

async function submitPrompt(page: Page): Promise<void> {
  await promptEditor(page).fill(CUSTOMER_PROMPT);
  await generateButton(page).click();
}

test.describe('MS16 - Entity AI assistance', () => {
  test.describe.configure({ timeout: 600_000 });

  test.beforeEach(async ({ browser }) => {
    scenario = undefined;
    createdModelName = undefined;
    setupContext = undefined;
    await prepareScenario(browser);
  });

  test.afterEach(async () => {
    try {
      await deleteScenarioModel();
    } finally {
      await setupContext?.close();
      setupContext = undefined;
      scenario = undefined;
      createdModelName = undefined;
    }
  });

  test('MS16-01: Load AI examples', async ({ page }) => {
    const dialog = await openEntityDialog(page, requireScenario().modelId);
    const examples = dialog.locator('app-ai-assist-panel .example-button');

    await expect(examples).toHaveCount(3);
    await expect(examples.nth(0)).toContainText('Customer master');
    await expect(examples.nth(1)).toContainText('SAP customer table');
    await expect(examples.nth(2)).toContainText('Sales order header');
  });

  test('MS16-02: Select an example and populate the prompt', async ({ page }) => {
    const dialog = await openEntityDialog(page, requireScenario().modelId);
    const examples = dialog.locator('app-ai-assist-panel .example-button');
    const customerExample = examples.nth(0);

    await expect(customerExample.locator('.example-copy > span'))
      .toHaveText('Customer master');
    await customerExample.getByRole('button', {
      name: 'Select',
      exact: true,
    }).first().click();
    await expect(promptEditor(page)).toHaveValue(CUSTOMER_PROMPT);
  });

  test('MS16-03: Submit a valid prompt', async ({ page }) => {
    const current = requireScenario();
    await openEntityDialog(page, current.modelId);
    await mockProposal(page, makeProposal());

    const requestPromise = page.waitForRequest((request) =>
      request.method() === 'POST' &&
      new URL(request.url()).pathname.endsWith(PROPOSAL_PATH),
    );

    await submitPrompt(page);
    const body = (await requestPromise).postDataJSON();

    expect(body).toMatchObject({
      data_model_id: current.modelId,
      prompt: CUSTOMER_PROMPT,
      regenerate: false,
    });
    await expect(page.locator('.entity-ai-proposal')).toContainText('CUSTOMER');
  });

  test('MS16-04: Block submission of an empty prompt', async ({ page }) => {
    await openEntityDialog(page, requireScenario().modelId);
    let requestCount = 0;

    await page.route(`**${PROPOSAL_PATH}`, async (route) => {
      requestCount += 1;
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(makeProposal()),
      });
    });

    await expect(promptEditor(page)).toHaveValue('');
    await expect(generateButton(page)).toBeDisabled();
    expect(requestCount).toBe(0);
  });

  test('MS16-05: Prevent duplicate submission while generating', async ({ page }) => {
    await openEntityDialog(page, requireScenario().modelId);

    let requestCount = 0;
    let releaseResponse!: () => void;
    let signalRequest!: () => void;
    const responseGate = new Promise<void>((resolve) => {
      releaseResponse = resolve;
    });
    const requestStarted = new Promise<void>((resolve) => {
      signalRequest = resolve;
    });

    await page.route(`**${PROPOSAL_PATH}`, async (route) => {
      requestCount += 1;
      signalRequest();
      await responseGate;
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(makeProposal()),
      });
    });

    try {
      await promptEditor(page).fill(CUSTOMER_PROMPT);
      await generateButton(page).click();
      await requestStarted;

      await expect(page.getByRole('button', {
        name: 'Generating...',
        exact: true,
      })).toBeDisabled();
      await expect(promptEditor(page)).toBeDisabled();
      expect(requestCount).toBe(1);
    } finally {
      releaseResponse();
    }

    await expect(page.locator('.entity-ai-proposal')).toContainText('CUSTOMER');
    expect(requestCount).toBe(1);
  });

  test('MS16-06: Display the received proposal', async ({ page }) => {
    await openEntityDialog(page, requireScenario().modelId);
    const expected = makeProposal({
      name: 'CUSTOMER_MASTER',
      description: 'Enterprise customer account and contact information.',
      population: 42_000,
      reasoning: 'The proposed entity captures the enterprise customer master.',
    });
    await mockProposal(page, expected);
    await submitPrompt(page);

    const result = page.locator('.entity-ai-proposal');
    await expect(result).toBeVisible();
    await expect(result).toContainText(expected.name);
    await expect(result).toContainText(expected.description);
    await expect(result).toContainText(String(expected.population));
    await expect(result).toContainText(expected.reasoning);
  });

  test('MS16-07: Regenerate an existing proposal', async ({ page }) => {
    const current = requireScenario();
    await openEntityDialog(page, current.modelId);

    const first = makeProposal({
      proposal_id: 'ms16-proposal-first',
      name: 'CUSTOMER',
    });
    const second = makeProposal({
      proposal_id: 'ms16-proposal-second',
      name: 'CUSTOMER_MASTER',
      description: 'Regenerated customer master proposal.',
      population: 60_000,
    });

    const bodies: Record<string, unknown>[] = [];
    let requestCount = 0;
    await page.route(`**${PROPOSAL_PATH}`, async (route) => {
      requestCount += 1;
      bodies.push(route.request().postDataJSON());
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(requestCount === 1 ? first : second),
      });
    });

    await submitPrompt(page);
    await expect(page.locator('.entity-ai-proposal')).toContainText('CUSTOMER');
    await page.locator('.entity-regenerate-button').click();
    await expect(page.locator('.entity-ai-proposal')).toContainText('CUSTOMER_MASTER');

    expect(bodies).toHaveLength(2);
    expect(bodies[0]).toMatchObject({
      data_model_id: current.modelId,
      prompt: CUSTOMER_PROMPT,
      regenerate: false,
    });
    expect(bodies[1]).toMatchObject({
      data_model_id: current.modelId,
      prompt: CUSTOMER_PROMPT,
      regenerate: true,
    });
  });

  test('MS16-08: Apply proposal values to the entity form', async ({ page }) => {
    const current = requireScenario();
    const dialog = await openEntityDialog(page, current.modelId);
    const expected = makeProposal({
      name: 'CUSTOMER_MASTER',
      description: 'Enterprise customer master data.',
      population: 75_000,
    });
    await mockProposal(page, expected);
    await submitPrompt(page);

    // Separate proposal generation/rendering from the apply-proposal action.
    // If this assertion fails, inspect the proposal API request/response and
    // the rendered dialog before investigating the acceptance activity.
    const proposal = dialog.locator('.entity-ai-proposal');
    await expect(proposal).toBeVisible();
    await expect(proposal).toContainText(expected.name);

    const applyProposalButton = dialog.locator(
      '.entity-use-proposal-button',
    );

    const activityResponsePromise = page.waitForResponse((response) =>
      response.request().method() === 'POST' &&
      new URL(response.url()).pathname.endsWith(ACTIVITY_PATH),
    );

    await applyProposalButton.click();

    await expect(dialog.locator('#entity-name')).toHaveValue(expected.name);
    await expect(dialog.locator('#entity-description')).toHaveValue(expected.description);
    await expect(dialog.locator('#entity-population')).toHaveValue(
      String(expected.population),
    );
    expect((await activityResponsePromise).status()).toBe(204);
  });

  test('MS16-09: Record proposal acceptance activity', async ({ page }) => {
    const current = requireScenario();
    const dialog = await openEntityDialog(page, current.modelId);
    const expected = makeProposal({ proposal_id: 'ms16-accepted-proposal' });
    await mockProposal(page, expected);
    await submitPrompt(page);

    const requestPromise = page.waitForRequest((request) =>
      request.method() === 'POST' &&
      new URL(request.url()).pathname.endsWith(ACTIVITY_PATH),
    );
    const responsePromise = page.waitForResponse((response) =>
      response.request().method() === 'POST' &&
      new URL(response.url()).pathname.endsWith(ACTIVITY_PATH),
    );

    await dialog.locator('.entity-use-proposal-button').click();

    expect((await requestPromise).postDataJSON()).toEqual({
      data_model_id: current.modelId,
      proposal_type: 'entity',
      action: 'ACCEPTED',
      proposal_id: expected.proposal_id,
    });
    expect((await responsePromise).status()).toBe(204);
  });

  test('MS16-10: Edit proposed values before saving', async ({ page }) => {
    const current = requireScenario();
    const dialog = await openEntityDialog(page, current.modelId);
    await mockProposal(page, makeProposal());
    await submitPrompt(page);

    await dialog.locator('.entity-use-proposal-button').click();

    const edited = {
      name: 'CUSTOMER_MASTER_EDITED',
      description: 'Reviewed and amended customer master definition.',
      population: 12_345,
    };
    await dialog.locator('#entity-name').fill(edited.name);
    await dialog.locator('#entity-description').fill(edited.description);
    await dialog.locator('#entity-population').fill(String(edited.population));

    const createRequestPromise = page.waitForRequest((request) => {
      const pathname = new URL(request.url()).pathname;
      return request.method() === 'POST' &&
        pathname.endsWith(
          `/data-models/${current.modelId}/specification/entities`,
        );
    });

    await dialog.getByRole('button', { name: 'Add Entity', exact: true }).click();
    const requestBody = JSON.stringify((await createRequestPromise).postDataJSON());

    expect(requestBody).toContain(edited.name);
    expect(requestBody).toContain(edited.description);
    expect(requestBody).toContain(String(edited.population));
    await expect(page.locator('app-model-studio-entity-node')).toContainText(edited.name);
  });

  test('MS16-11: Cancel after applying a proposal without saving', async ({ page }) => {
    const current = requireScenario();
    const dialog = await openEntityDialog(page, current.modelId);
    await mockProposal(page, makeProposal());

    let createRequestCount = 0;
    page.on('request', (request) => {
      const pathname = new URL(request.url()).pathname;
      if (
        request.method() === 'POST' &&
        pathname.endsWith(
          `/data-models/${current.modelId}/specification/entities`,
        )
      ) {
        createRequestCount += 1;
      }
    });

    await submitPrompt(page);
    await dialog.locator('.entity-use-proposal-button').click();
    await expect(dialog.locator('#entity-name')).toHaveValue('CUSTOMER');

    await dialog.getByRole('button', { name: 'Cancel', exact: true }).click();
    await expect(dialog).toBeHidden();
    expect(createRequestCount).toBe(0);

    await page.reload();
    await expect(page).toHaveURL(new RegExp(`/workspace/${current.modelId}/model-studio$`));
    await expect(page.locator('app-model-studio-entity-node')).toHaveCount(0);
    await expect(page.locator('.canvas-empty-state')).toBeVisible();
  });

  test('MS16-12: Display AI error and allow retry', async ({ page }) => {
    await openEntityDialog(page, requireScenario().modelId);
    let requestCount = 0;

    await page.route(`**${PROPOSAL_PATH}`, async (route) => {
      requestCount += 1;
      if (requestCount === 1) {
        await route.fulfill({
          status: 503,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'AI service temporarily unavailable.' }),
        });
        return;
      }

      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(makeProposal({
          proposal_id: 'ms16-retry-proposal',
          name: 'CUSTOMER_RETRY',
        })),
      });
    });

    await submitPrompt(page);
    await expect(page.getByRole('alert'))
      .toContainText('AI service temporarily unavailable.');
    await expect(generateButton(page)).toBeEnabled();

    await generateButton(page).click();
    await expect(page.locator('.entity-ai-proposal')).toContainText('CUSTOMER_RETRY');
    expect(requestCount).toBe(2);
  });
});
