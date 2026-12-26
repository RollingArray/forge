/**
 * MS17 - Field AI Assistance E2E
 * Verify the field AI proposal lifecycle with isolated models and deterministic AI responses.
 */
import { test, expect, Browser, BrowserContext, Page, Locator } from '@playwright/test';
import { randomUUID } from 'node:crypto';
import { getE2EEnvironment } from '../support/e2e-environment';

const environment = getE2EEnvironment('development');
const CAPABILITIES_PATH = '/api/v1/ai/capabilities';
const PROPOSAL_PATH = '/api/v1/ai/fields/propose';
const ACTIVITY_PATH = '/api/v1/ai/proposals/activity';

interface Scenario {
  modelId: string;
  modelName: string;
}

interface FieldProposal {
  name: string;
  type: 'IDENTIFIER' | 'STRING' | 'INTEGER' | 'DECIMAL' | 'BOOLEAN' | 'CATEGORICAL';
  identity?: { strategy: 'SEQUENTIAL_ID' };
  generation?: {
    strategy: 'RANDOM';
    distribution?: string;
    generator?: string;
    parameters?: Record<string, unknown>;
  };
}

interface ProposalResponse {
  proposal_id: string;
  status: 'PROPOSE' | 'CLARIFY' | 'UNSUPPORTED';
  message: string;
  proposal: FieldProposal | null;
}

let setupContext: BrowserContext | undefined;
let scenario: Scenario | undefined;
let createdModelName: string | undefined;

function requireScenario(): Scenario {
  if (!scenario) throw new Error('MS17 field AI scenario was not initialized.');
  return scenario;
}

function proposalResponse(
  proposal: FieldProposal,
  proposalId = 'ms17-proposal-001',
  message = 'Review this proposed field definition.',
): ProposalResponse {
  return {
    proposal_id: proposalId,
    status: 'PROPOSE',
    message,
    proposal,
  };
}

function identifierProposal(name = 'COMPONENT_ID'): FieldProposal {
  return {
    name,
    type: 'IDENTIFIER',
    identity: { strategy: 'SEQUENTIAL_ID' },
  };
}

function integerProposal(name = 'QUANTITY'): FieldProposal {
  return {
    name,
    type: 'INTEGER',
    generation: {
      strategy: 'RANDOM',
      distribution: 'DISCRETE_UNIFORM',
      parameters: { minimum: 1, maximum: 100 },
    },
  };
}

async function createScenarioModel(page: Page): Promise<Scenario> {
  const uniqueId = `${Date.now()}-${randomUUID().slice(0, 8)}`;
  const modelName = `FORGE MS17 E2E ${uniqueId}`;

  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();
  await page.locator('.create-dataModel-card').click();

  const dialog = page.getByRole('dialog', { name: 'New Data Model' });
  await expect(dialog).toBeVisible();
  await page.locator('#data-model-name').fill(modelName);
  await page.locator('#data-model-description').fill(
    `MS17 field AI assistance scenario ${uniqueId}`,
  );
  await dialog.locator('button.save-button').click();

  await expect(page).toHaveURL(/\/workspace\/[^/]+\/model-studio$/, {
    timeout: 30_000,
  });
  const match = page.url().match(/\/workspace\/([^/]+)\/model-studio$/);
  expect(match, 'Expected model ID in Model Studio URL').not.toBeNull();

  return { modelId: match![1], modelName };
}

async function createCustomerEntity(page: Page, modelId: string): Promise<void> {
  await page.goto(`/workspace/${modelId}/model-studio`);
  await expect(page).toHaveURL(new RegExp(`/workspace/${modelId}/model-studio$`));

  await page.locator('app-specification-entry-panel')
    .getByRole('button', { name: /Add Entity/ }).click();

  const dialog = page.getByRole('dialog', { name: 'Add Entity', exact: true });
  await expect(dialog).toBeVisible();
  await dialog.locator('#entity-name').fill('Customer');
  await dialog.locator('#entity-description').fill('Customer master record for MS17 field tests.');

  const population = dialog.locator('#entity-population');
  if (await population.count()) {
    await population.fill('100');
  }

  await dialog.getByRole('button', { name: 'Add Entity', exact: true }).click();
  await expect(dialog).toBeHidden({ timeout: 30_000 });
  await expect(page.locator('app-model-studio-entity-node').filter({ hasText: 'Customer' }))
    .toHaveCount(1);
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
  await createCustomerEntity(setupPage, model.modelId);
  await setupPage.close();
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

    expect(count, 'Cleanup must identify exactly one MS17-owned model before deletion').toBe(1);
    const actionsButton = card.getByRole('button', { name: 'Data Model actions' });
    await actionsButton.click();
    const menu = card.getByRole('menu');
    await expect(menu).toBeVisible();
    await menu.getByRole('menuitem', { name: /Edit/ }).click();

    const editDialog = page.getByRole('dialog', { name: 'Edit Data Model' });
    await expect(editDialog).toBeVisible();
    await editDialog.locator('button.delete-button').click();

    const confirmation = page.getByRole('dialog', { name: 'Delete this Data Model?' });
    await expect(confirmation).toBeVisible();
    await expect(confirmation).toContainText(createdModelName);
    await confirmation.locator('button.confirm-button').click();
    await expect(card).toHaveCount(0, { timeout: 30_000 });
  } finally {
    await page.close();
  }
}

async function mockCapabilities(page: Page): Promise<void> {
  await page.route(`**${CAPABILITIES_PATH}`, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        available: true,
        model: 'ms17-e2e-model',
        mode: 'mock',
        message: 'FORGE AI field authoring is available.',
      }),
    });
  });
}

async function openFieldDialog(page: Page, modelId: string) {
  await mockCapabilities(page);
  await page.goto(`/workspace/${modelId}/model-studio`);
  await expect(page).toHaveURL(new RegExp(`/workspace/${modelId}/model-studio$`));

  const entityNode = page.locator('app-model-studio-entity-node').filter({ hasText: 'Customer' });
  await expect(entityNode).toHaveCount(1);
  await entityNode.click();

  const inspector = page.locator('app-model-studio-entity-inspector');
  await inspector.getByRole('button', { name: 'Fields', exact: true }).click();

  const addFieldButton = inspector.locator(
    'app-inspector-fields .inspector-action, app-inspector-fields .empty-action',
  );
  await expect(addFieldButton).toBeVisible();
  await addFieldButton.click();

  const dialog = page.getByRole('dialog', { name: 'Add Field', exact: true });
  await expect(dialog).toBeVisible();
  await expect(dialog.locator('app-field-ai-assist-panel')).toBeVisible();
  return { dialog, inspector };
}

function promptEditor(dialog: Locator): Locator {
  return dialog.locator('app-field-ai-assist-panel textarea');
}

function generateButton(dialog: Locator): Locator {
  return dialog.locator('app-field-ai-assist-panel .generate-button');
}

async function mockProposal(
  page: Page,
  response: ProposalResponse,
): Promise<void> {
  await page.route(`**${PROPOSAL_PATH}`, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(response),
    });
  });
}

async function submitPrompt(dialog: Locator, prompt: string): Promise<void> {
  await promptEditor(dialog).fill(prompt);
  await generateButton(dialog).click();
}

const IDENTIFIER_PROMPT = 'Create a unique identifier for each aerospace component.';
const INTEGER_PROMPT = 'Generate quantities between 1 and 100.';

test.describe('MS17 - Field AI assistance', () => {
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

  test('MS17-01: Load field AI examples', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    const examples = dialog.locator('app-field-ai-assist-panel .example-button');

    await expect(examples).toHaveCount(18);
    await expect(examples.first()).toContainText('Unique identifier');
    await expect(examples.last()).toContainText('Maintenance interval');
  });

  test('MS17-02: Select an example and populate the prompt', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    const example = dialog.locator('app-field-ai-assist-panel .example-button')
      .filter({ hasText: 'Unique identifier' });

    await example.locator('.example-select-button').click();
    await expect(promptEditor(dialog)).toHaveValue(IDENTIFIER_PROMPT);
  });

  test('MS17-03: Submit a valid prompt', async ({ page }) => {
    const current = requireScenario();
    const { dialog } = await openFieldDialog(page, current.modelId);
    await mockProposal(page, proposalResponse(identifierProposal()));

    const requestPromise = page.waitForRequest((request) =>
      request.method() === 'POST' &&
      new URL(request.url()).pathname.endsWith(PROPOSAL_PATH),
    );

    await submitPrompt(dialog, IDENTIFIER_PROMPT);
    const body = (await requestPromise).postDataJSON();

    expect(body).toMatchObject({
      data_model_id: current.modelId,
      regenerate: false,
      mode: 'CREATE',
      entity_name: 'Customer',
      request: IDENTIFIER_PROMPT,
      existing_field: null,
    });
    await expect(dialog.locator('.proposal-result')).toContainText('COMPONENT_ID');
  });

  test('MS17-04: Block submission of an empty prompt', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    let requestCount = 0;

    await page.route(`**${PROPOSAL_PATH}`, async (route) => {
      requestCount += 1;
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(proposalResponse(identifierProposal())),
      });
    });

    await expect(promptEditor(dialog)).toHaveValue('');
    await expect(generateButton(dialog)).toBeDisabled();
    expect(requestCount).toBe(0);
  });

  test('MS17-05: Block duplicate submission while a request is pending', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    let requestCount = 0;
    let releaseResponse!: () => void;
    let signalRequest!: () => void;
    const responseGate = new Promise<void>((resolve) => { releaseResponse = resolve; });
    const requestStarted = new Promise<void>((resolve) => { signalRequest = resolve; });

    await page.route(`**${PROPOSAL_PATH}`, async (route) => {
      requestCount += 1;
      signalRequest();
      await responseGate;
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(proposalResponse(identifierProposal())),
      });
    });

    try {
      await promptEditor(dialog).fill(IDENTIFIER_PROMPT);
      await generateButton(dialog).click();
      await requestStarted;
      await expect(generateButton(dialog)).toBeDisabled();
      await expect(promptEditor(dialog)).toBeDisabled();
      expect(requestCount).toBe(1);
    } finally {
      releaseResponse();
    }

    await expect(dialog.locator('.proposal-result')).toContainText('COMPONENT_ID');
    expect(requestCount).toBe(1);
  });

  test('MS17-06: Display the received field name and type proposal', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    const expected = proposalResponse({
      name: 'COMPONENT_DESCRIPTION',
      type: 'STRING',
      generation: {
        strategy: 'RANDOM',
        generator: 'SEMANTIC',
        parameters: { description: 'Realistic aerospace component descriptions.', mode: 'VOCABULARY' },
      },
    });
    await mockProposal(page, expected);
    await submitPrompt(dialog, 'Generate realistic aerospace component descriptions.');

    const result = dialog.locator('.proposal-result');
    await expect(result).toBeVisible();
    await expect(result).toContainText('COMPONENT_DESCRIPTION');
    await expect(result).toContainText('STRING');
  });

  test('MS17-07: Display a valid sequential identity strategy', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    await mockProposal(page, proposalResponse(identifierProposal('AEROSPACE_COMPONENT_ID')));
    await submitPrompt(dialog, IDENTIFIER_PROMPT);

    const result = dialog.locator('.proposal-result');
    await expect(result).toContainText('AEROSPACE_COMPONENT_ID');
    await expect(result).toContainText('IDENTIFIER');
    await expect(result).toContainText('SEQUENTIAL_ID');
  });

  test('MS17-08: Display generator, distribution and configuration parameters', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    const expected = proposalResponse({
      name: 'COMPONENT_QUANTITY',
      type: 'INTEGER',
      generation: {
        strategy: 'RANDOM',
        distribution: 'DISCRETE_UNIFORM',
        parameters: { minimum: 1, maximum: 100 },
      },
    });
    await mockProposal(page, expected);
    await submitPrompt(dialog, INTEGER_PROMPT);

    const result = dialog.locator('.proposal-result');
    await expect(result).toContainText('COMPONENT_QUANTITY');
    await expect(result).toContainText('DISCRETE_UNIFORM');

    await dialog.locator('.proposal-actions .primary-button').click();
    await expect(dialog.locator('#field-name')).toHaveValue('COMPONENT_QUANTITY');
    await expect(dialog.locator('#minimum')).toHaveValue('1');
    await expect(dialog.locator('#maximum')).toHaveValue('100');
  });

  test('MS17-09: Display a CLARIFY response', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    await mockProposal(page, {
      proposal_id: 'ms17-clarify-001',
      status: 'CLARIFY',
      message: 'Please specify the range and data type for this field.',
      proposal: null,
    });
    await submitPrompt(dialog, 'Generate a suitable value.');

    await expect(dialog.locator('.clarify-result')).toBeVisible();
    await expect(dialog.locator('.clarify-result'))
      .toContainText('Please specify the range and data type');
  });

  test('MS17-10: Explain an UNSUPPORTED response', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    await mockProposal(page, {
      proposal_id: 'ms17-unsupported-001',
      status: 'UNSUPPORTED',
      message: 'This request requires a field type that FORGE does not support.',
      proposal: null,
    });
    await submitPrompt(dialog, 'Create a self-aware field that predicts the future.');

    await expect(dialog.locator('.unsupported-result')).toBeVisible();
    await expect(dialog.locator('.unsupported-result'))
      .toContainText('This request requires a field type');
  });

  test('MS17-11: Display an AI API error and retain manual authoring', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    let requestCount = 0;

    await page.route(`**${PROPOSAL_PATH}`, async (route) => {
      requestCount += 1;
      await route.fulfill({
        status: 503,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'AI service temporarily unavailable.' }),
      });
    });

    await submitPrompt(dialog, IDENTIFIER_PROMPT);
    await expect(dialog.locator('.error-result'))
      .toContainText('FORGE AI could not generate a field proposal');
    await expect(generateButton(dialog)).toBeEnabled();
    await expect(dialog.locator('#field-name')).toBeVisible();
    expect(requestCount).toBe(1);
  });

  test('MS17-12: Regenerate a proposal', async ({ page }) => {
    const current = requireScenario();
    const { dialog } = await openFieldDialog(page, current.modelId);
    const first = proposalResponse(identifierProposal('COMPONENT_ID'), 'ms17-first');
    const second = proposalResponse(identifierProposal('AEROSPACE_COMPONENT_ID'), 'ms17-second');
    const requestBodies: Record<string, unknown>[] = [];
    let count = 0;

    await page.route(`**${PROPOSAL_PATH}`, async (route) => {
      count += 1;
      requestBodies.push(route.request().postDataJSON());
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(count === 1 ? first : second),
      });
    });

    await submitPrompt(dialog, IDENTIFIER_PROMPT);
    await expect(dialog.locator('.proposal-result')).toContainText('COMPONENT_ID');
    await dialog.locator('.proposal-actions .secondary-button').click();
    await expect(dialog.locator('.proposal-result')).toContainText('AEROSPACE_COMPONENT_ID');

    expect(requestBodies).toHaveLength(2);
    expect(requestBodies[0]).toMatchObject({
      data_model_id: current.modelId,
      regenerate: false,
      request: IDENTIFIER_PROMPT,
    });
    expect(requestBodies[1]).toMatchObject({
      data_model_id: current.modelId,
      regenerate: true,
      request: IDENTIFIER_PROMPT,
    });
  });

  test('MS17-13: Apply a proposal to populate the manual field form', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    await mockProposal(page, proposalResponse(integerProposal()));
    await submitPrompt(dialog, INTEGER_PROMPT);

    await expect(dialog.locator('.proposal-result')).toContainText('QUANTITY');
    await dialog.locator('.proposal-actions .primary-button').click();

    await expect(dialog.locator('#field-name')).toHaveValue('QUANTITY');
    await expect(dialog.locator('#minimum')).toHaveValue('1');
    await expect(dialog.locator('#maximum')).toHaveValue('100');
  });

  test('MS17-14: Review and modify proposed field values', async ({ page }) => {
    const { dialog } = await openFieldDialog(page, requireScenario().modelId);
    await mockProposal(page, proposalResponse(integerProposal('ORDER_QUANTITY')));
    await submitPrompt(dialog, INTEGER_PROMPT);
    await dialog.locator('.proposal-actions .primary-button').click();

    await dialog.locator('#field-name').fill('REVIEWED_ORDER_QUANTITY');
    await dialog.locator('#minimum').fill('5');
    await dialog.locator('#maximum').fill('250');

    await expect(dialog.locator('#field-name')).toHaveValue('REVIEWED_ORDER_QUANTITY');
    await expect(dialog.locator('#minimum')).toHaveValue('5');
    await expect(dialog.locator('#maximum')).toHaveValue('250');
    await expect(dialog.locator('.save-button')).toBeEnabled();
  });

  test('MS17-15: Save the reviewed field and verify it in the reloaded specification', async ({ page }) => {
    const current = requireScenario();
    // A field cannot be persisted until its entity has an identity definition.
    // Create the prerequisite through the normal manual field-authoring UI.
    const identitySetup = await openFieldDialog(page, current.modelId);
    await identitySetup.dialog.locator('#field-name').fill('CUSTOMER_ID');
    await identitySetup.dialog.getByText('Unique ID', { exact: true }).click();
    await expect(identitySetup.dialog.getByText('Sequential IDs', { exact: true })).toBeVisible();

    const identityResponsePromise = page.waitForResponse((response) => {
      const pathname = new URL(response.url()).pathname;
      return response.request().method() === 'POST' &&
        pathname.endsWith(
          `/data-models/${current.modelId}/specification/entities/Customer/fields`,
        );
    });

    await identitySetup.dialog.locator('.save-button').click();
    const identityResponse = await identityResponsePromise;
    const identityResponseText = await identityResponse.text();
    expect(
      identityResponse.status(),
      `Customer identity field creation should succeed. API response: ${identityResponseText}`,
    ).toBe(201);

    const identityCreated = JSON.parse(identityResponseText);
    expect(identityCreated).toMatchObject({
      name: 'CUSTOMER_ID',
      type: 'IDENTIFIER',
      identity: { strategy: 'SEQUENTIAL_ID', start: 1 },
    });
    await expect(identitySetup.dialog).toBeHidden({ timeout: 30_000 });

    // Reopen the dialog for the actual AI-assisted field persistence scenario.
    const { dialog, inspector } = await openFieldDialog(page, current.modelId);
    const fieldName = `MS17_PERSISTED_${randomUUID().slice(0, 8)}`;

    await mockProposal(page, proposalResponse(integerProposal(fieldName)));
    await submitPrompt(dialog, INTEGER_PROMPT);
    await dialog.locator('.proposal-actions .primary-button').click();

    await dialog.locator('#minimum').fill('7');
    await dialog.locator('#maximum').fill('77');

    const createResponsePromise = page.waitForResponse((response) => {
      const pathname = new URL(response.url()).pathname;
      return response.request().method() === 'POST' &&
        pathname.endsWith(
          `/data-models/${current.modelId}/specification/entities/Customer/fields`,
        );
    });

    await dialog.locator('.save-button').click();
    const createResponse = await createResponsePromise;
    const responseText = await createResponse.text();

    expect(
      createResponse.status(),
      `Field creation should succeed. API response: ${responseText}`,
    ).toBe(201);

    const created = JSON.parse(responseText);
    expect(created).toMatchObject({
      name: fieldName,
      type: 'INTEGER',
      generation: {
        strategy: 'RANDOM',
        distribution: 'DISCRETE_UNIFORM',
        parameters: { minimum: 7, maximum: 77 },
      },
    });

    await expect(dialog).toBeHidden({ timeout: 30_000 });
    await expect(
      inspector.locator('.field-card-name').filter({ hasText: fieldName }),
    ).toHaveCount(1, { timeout: 30_000 });
  });
});
