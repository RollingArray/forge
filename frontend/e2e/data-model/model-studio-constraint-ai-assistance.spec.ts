/**
 * MS20 - Constraint AI Assistance E2E
 * Independent model per scenario; deterministic AI endpoint responses.
 */
import { test, expect, Browser, BrowserContext, Page, Locator } from '@playwright/test';
import { randomUUID } from 'node:crypto';
import { getE2EEnvironment } from '../support/e2e-environment';

const ENTITY = 'TestRecord';
const FIELD = 'INTEGER_UNIFORM';
const CAP = '/api/v1/ai/capabilities';
const PROPOSE = '/api/v1/ai/constraints/propose';
const ACTIVITY = '/api/v1/ai/proposals/activity';
const PROMPT = `${ENTITY}.${FIELD} must be greater than or equal to 18.`;
const RULE: ConstraintRule = {
  entity: ENTITY,
  field: FIELD,
  operator: '>=',
  value: 18,
};
const environment = getE2EEnvironment('development');

interface Scenario { modelId: string; modelName: string; }
interface ConstraintRule {
  entity: string;
  field: string;
  operator: string;
  value: string | number | boolean;
}
interface ProposalResponse {
  proposal_id: string;
  status: 'PROPOSE' | 'CLARIFY' | 'UNSUPPORTED';
  message: string;
  proposal: ConstraintRule | null;
}

let setupContext: BrowserContext | undefined;
let scenario: Scenario | undefined;
let createdModelName: string | undefined;

function currentScenario(): Scenario {
  if (!scenario) throw new Error('MS20 scenario was not initialized.');
  return scenario;
}

function proposal(
  rule: ConstraintRule = RULE,
  id = 'ms20-proposal-001',
  message = 'The requested numeric constraint is clear.',
): ProposalResponse {
  return { proposal_id: id, status: 'PROPOSE', message, proposal: { ...rule } };
}

function fieldCsv(field: string, type: string, options: Record<string, string> = {}): string {
  const columns = [
    'entity', 'field', 'type', 'identity_position', 'identity_strategy',
    'generation_strategy', 'distribution', 'generator', 'minimum', 'maximum',
    'minimum_length', 'maximum_length', 'character_set', 'pattern',
    'semantic_description', 'semantic_mode', 'values',
  ];
  const values = { entity: ENTITY, field, type, ...options };
  return columns.map((column) => {
    const value = values[column as keyof typeof values] ?? '';
    return /[",\r\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
  }).join(',');
}

async function createModel(page: Page): Promise<Scenario> {
  const id = `${Date.now()}-${randomUUID().slice(0, 8)}`;
  const modelName = `FORGE MS20 E2E ${id}`;
  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();
  await page.locator('.create-dataModel-card').click();
  const dialog = page.getByRole('dialog', { name: 'New Data Model' });
  await expect(dialog).toBeVisible();
  await page.locator('#data-model-name').fill(modelName);
  await page.locator('#data-model-description').fill(`MS20 constraint AI scenario ${id}`);
  await expect(dialog.locator('button.save-button')).toBeEnabled();
  await dialog.locator('button.save-button').click();
  await expect(page).toHaveURL(/\/workspace\/[^/]+\/model-studio$/, { timeout: 30_000 });
  const match = page.url().match(/\/workspace\/([^/]+)\/model-studio$/);
  expect(match, 'Expected model ID in Model Studio URL').not.toBeNull();
  return { modelId: match![1], modelName };
}

async function importSpecification(page: Page, modelId: string): Promise<void> {
  await page.getByRole('button', { name: /CSV Specification/ }).click();
  await expect(page).toHaveURL(new RegExp(`/workspace/${modelId}/specification-wizard$`));
  await page.getByRole('tab', { name: 'Entities', exact: true }).click();
  await page.locator('#csv-section-input').fill([
    'entity,description,population_count,population_scaling',
    `${ENTITY},MS20 constraint AI test entity,12,FIXED`,
  ].join('\n'));

  await page.getByRole('tab', { name: 'Fields & Keys', exact: true }).click();
  const fields = [
    [
      'entity', 'field', 'type', 'identity_position', 'identity_strategy',
      'generation_strategy', 'distribution', 'generator', 'minimum', 'maximum',
      'minimum_length', 'maximum_length', 'character_set', 'pattern',
      'semantic_description', 'semantic_mode', 'values',
    ].join(','),
    fieldCsv('RECORD_ID', 'IDENTIFIER', {
      identity_position: '1', identity_strategy: 'SEQUENTIAL_ID',
    }),
    fieldCsv(FIELD, 'INTEGER', {
      generation_strategy: 'RANDOM', distribution: 'UNIFORM',
      minimum: '10', maximum: '20',
    }),
    fieldCsv('DECIMAL_UNIFORM', 'DECIMAL', {
      generation_strategy: 'RANDOM', distribution: 'UNIFORM',
      minimum: '1.00', maximum: '9.99',
    }),
    fieldCsv('PRODUCT_TIER', 'CATEGORICAL', {
      generation_strategy: 'RANDOM', distribution: 'CATEGORICAL',
      values: '["Gold"]',
    }),
  ];
  await page.locator('#csv-section-input').fill(fields.join('\n'));

  const empty: Record<string, string> = {
    'Foreign Keys': 'source_entity,source_fields,target_entity',
    Relationships: 'source_entity,target_entity,type,source_participation,target_participation',
    Constraints: 'entity,field,operator,value',
  };
  for (const [tab, csv] of Object.entries(empty)) {
    await page.getByRole('tab', { name: tab, exact: true }).click();
    await page.locator('#csv-section-input').fill(csv);
  }

  await page.getByRole('button', { name: /^Prepare replacement$/ }).click();
  await expect(page).toHaveURL(new RegExp(`/workspace/${modelId}/model-validation$`), {
    timeout: 60_000,
  });
  const confirm = page.getByRole('button', { name: 'Confirm replacement', exact: true });
  await expect(confirm).toBeEnabled({ timeout: 60_000 });
  page.once('dialog', (d) => d.accept());
  await confirm.click();
  await expect(page.getByText('Specification replacement complete')).toBeVisible({
    timeout: 60_000,
  });
  await page.goto(`/workspace/${modelId}/model-studio`);
  await expect(page).toHaveURL(new RegExp(`/workspace/${modelId}/model-studio$`), {
    timeout: 60_000,
  });
}

async function prepare(browser: Browser): Promise<void> {
  setupContext = await browser.newContext({
    baseURL: environment.frontendBaseURL,
    storageState: environment.authStatePath,
  });
  const setupPage = await setupContext.newPage();
  try {
    scenario = await createModel(setupPage);
    createdModelName = scenario.modelName;
    await importSpecification(setupPage, scenario.modelId);
  } finally {
    await setupPage.close();
  }
}

async function cleanup(): Promise<void> {
  if (!setupContext || !createdModelName) return;
  const page = await setupContext.newPage();
  try {
    await page.goto('/workspace');
    await expect(page.locator('app-workspace')).toBeVisible();
    const card = page.locator('.dataModel-card').filter({
      has: page.getByRole('heading', { name: createdModelName, exact: true }),
    });
    const count = await card.count();
    if (!count) return;
    expect(count, 'Cleanup must identify exactly one MS20-owned model').toBe(1);
    await card.getByRole('button', { name: 'Data Model actions' }).click();
    const menu = card.getByRole('menu');
    await expect(menu).toBeVisible();
    await menu.getByRole('menuitem', { name: /Edit/ }).click();
    const edit = page.getByRole('dialog', { name: 'Edit Data Model' });
    await expect(edit).toBeVisible();
    await edit.locator('button.delete-button').click();
    const confirmation = page.getByRole('dialog', { name: 'Delete this Data Model?' });
    await expect(confirmation).toContainText(createdModelName);
    await confirmation.locator('button.confirm-button').click();
    await expect(card).toHaveCount(0, { timeout: 30_000 });
  } finally {
    await page.close();
  }
}

async function mockCapability(page: Page): Promise<void> {
  await page.route(`**${CAP}`, (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({
      available: true, provider: 'ms20-e2e', mode: 'mock',
      model: 'ms20-e2e-model',
      message: 'FORGE AI constraint authoring is available.',
    }),
  }));
}

async function mockProposal(page: Page, response: ProposalResponse): Promise<void> {
  await page.route(`**${PROPOSE}`, (route) => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify(response),
  }));
}

async function openDialog(page: Page): Promise<Locator> {
  const s = currentScenario();
  await mockCapability(page);
  await page.goto(`/workspace/${s.modelId}/model-studio`);
  const node = page.locator('app-model-studio-entity-node').filter({ hasText: ENTITY });
  await expect(node).toHaveCount(1);
  await node.click();
  const inspector = page.locator('app-model-studio-entity-inspector');
  await expect(inspector).toBeVisible();
  await inspector.getByRole('button', { name: /Constraints/ }).click();
  await expect(inspector.locator('app-inspector-constraints')).toBeVisible();
  const add = inspector.locator(
    'app-inspector-constraints .inspector-action, app-inspector-constraints .empty-action',
  );
  await expect(add).toBeVisible();
  await add.click();
  const dialog = page.getByRole('dialog', { name: 'Add Constraint', exact: true });
  await expect(dialog).toBeVisible();
  await expect(dialog.locator('app-ai-assist-panel')).toBeVisible();
  return dialog;
}

function panel(dialog: Locator): Locator {
  return dialog.locator('app-ai-assist-panel');
}
function promptInput(dialog: Locator): Locator {
  return panel(dialog).getByRole('textbox', {
    name: 'Describe what you want FORGE AI to propose',
  });
}
function generate(dialog: Locator): Locator {
  return panel(dialog).locator(
    '.ai-assist-input-footer app-forge-button button.forge-button',
  );
}
async function submit(dialog: Locator, text: string): Promise<void> {
  await promptInput(dialog).fill(text);
  await generate(dialog).click();
}
async function openInspector(page: Page): Promise<void> {
  const node = page.locator('app-model-studio-entity-node').filter({ hasText: ENTITY });
  await expect(node).toHaveCount(1);
  await node.click();
  const inspector = page.locator('app-model-studio-entity-inspector');
  await inspector.getByRole('button', { name: /Constraints/ }).click();
  await expect(inspector.locator('app-inspector-constraints')).toBeVisible();
}
function rowFor(page: Page): Locator {
  return page.locator('app-inspector-constraints app-inspector-row').filter({
    has: page.locator('.constraint-field', { hasText: `${ENTITY}.${FIELD}` }),
  });
}

test.describe('MS20 - Constraint AI assistance', () => {
  test.describe.configure({ timeout: 600_000 });

  test.beforeEach(async ({ browser }) => {
    scenario = undefined;
    createdModelName = undefined;
    setupContext = undefined;
    await prepare(browser);
  });

  test.afterEach(async () => {
    try {
      await cleanup();
    } finally {
      await setupContext?.close();
      setupContext = undefined;
      scenario = undefined;
      createdModelName = undefined;
    }
  });

  test('MS20-01: Load constraint AI examples', async ({ page }) => {
    const dialog = await openDialog(page);
    const examples = panel(dialog).locator('.examples-list .example-button');
    await expect(examples).toHaveCount(4);
    await expect(examples).toContainText([
      'Minimum age', 'Positive quantity', 'Maximum value', 'Status value',
    ]);
  });

  test('MS20-02: Submit a constraint prompt', async ({ page }) => {
    const s = currentScenario();
    const dialog = await openDialog(page);
    await mockProposal(page, proposal());
    const requestPromise = page.waitForRequest((r) =>
      r.method() === 'POST' && new URL(r.url()).pathname.endsWith(PROPOSE),
    );
    await submit(dialog, PROMPT);
    const body = (await requestPromise).postDataJSON();
    expect(body).toMatchObject({
      data_model_id: s.modelId, regenerate: false, mode: 'CREATE',
      entities: [{
        name: ENTITY,
        fields: expect.arrayContaining([{ name: FIELD, type: 'INTEGER' }]),
      }],
      request: PROMPT, existing_constraint: null,
    });
    await expect(dialog.locator('.constraint-ai-proposal')).toBeVisible();
  });

  test('MS20-03: Block submission of an empty prompt', async ({ page }) => {
    const dialog = await openDialog(page);
    let requests = 0;
    await page.route(`**${PROPOSE}`, async (route) => {
      requests += 1;
      await route.fulfill({
        status: 200, contentType: 'application/json', body: JSON.stringify(proposal()),
      });
    });
    await expect(promptInput(dialog)).toHaveValue('');
    await expect(generate(dialog)).toBeDisabled();
    expect(requests).toBe(0);
  });

  test('MS20-04: Display entity, field, operator and value in the proposal', async ({ page }) => {
    const dialog = await openDialog(page);
    await mockProposal(page, proposal());
    await submit(dialog, PROMPT);
    const result = dialog.locator('.constraint-ai-proposal .proposal-rule');
    await expect(result).toContainText(ENTITY);
    await expect(result).toContainText(FIELD);
    await expect(result).toContainText('>=');
    await expect(result).toContainText('18');
  });

  test('MS20-05: Display a CLARIFY response', async ({ page }) => {
    const dialog = await openDialog(page);
    await mockProposal(page, {
      proposal_id: 'ms20-clarify-001', status: 'CLARIFY',
      message: 'Please specify the numeric field and comparison value.',
      proposal: null,
    });
    await submit(dialog, 'Apply a suitable restriction.');
    const result = dialog.locator('.constraint-ai-response');
    await expect(result).toBeVisible();
    await expect(result).toContainText('More information needed');
    await expect(result).toContainText('Please specify the numeric field and comparison value.');
  });

  test('MS20-06: Explain an UNSUPPORTED response', async ({ page }) => {
    const dialog = await openDialog(page);
    await mockProposal(page, {
      proposal_id: 'ms20-unsupported-001', status: 'UNSUPPORTED',
      message: 'This request cannot be represented as a supported field constraint.',
      proposal: null,
    });
    await submit(dialog, 'Make this field predict future events.');
    const result = dialog.locator('.constraint-ai-response');
    await expect(result).toBeVisible();
    await expect(result).toContainText('Constraint not supported');
    await expect(result).toContainText(
      'This request cannot be represented as a supported field constraint.',
    );
  });

  test('MS20-07: Display an AI API error and retain manual authoring', async ({ page }) => {
    const dialog = await openDialog(page);
    let requests = 0;
    await page.route(`**${PROPOSE}`, async (route) => {
      requests += 1;
      await route.fulfill({
        status: 503, contentType: 'application/json',
        body: JSON.stringify({ detail: 'AI service temporarily unavailable.' }),
      });
    });
    await submit(dialog, PROMPT);
    await expect(dialog.locator('.constraint-ai-response'))
      .toContainText('AI service temporarily unavailable.');
    await expect(generate(dialog)).toBeEnabled();
    await expect(dialog.locator('.field-grid')).toBeVisible();
    expect(requests).toBe(1);
  });

  test('MS20-08: Regenerate a constraint proposal', async ({ page }) => {
    const s = currentScenario();
    const dialog = await openDialog(page);
    const first = proposal({ ...RULE, value: 18 }, 'ms20-first');
    const second = proposal({ ...RULE, value: 21 }, 'ms20-second');
    const bodies: Record<string, unknown>[] = [];
    let count = 0;
    await page.route(`**${PROPOSE}`, async (route) => {
      count += 1;
      bodies.push(route.request().postDataJSON());
      await route.fulfill({
        status: 200, contentType: 'application/json',
        body: JSON.stringify(count === 1 ? first : second),
      });
    });
    await submit(dialog, PROMPT);
    await expect(dialog.locator('.constraint-ai-proposal')).toContainText('18');
    await dialog.locator('.constraint-ai-proposal .regenerate-button').click();
    await expect(dialog.locator('.constraint-ai-proposal')).toContainText('21');
    expect(bodies).toHaveLength(2);
    expect(bodies[0]).toMatchObject({
      data_model_id: s.modelId, regenerate: false, request: PROMPT,
    });
    expect(bodies[1]).toMatchObject({
      data_model_id: s.modelId, regenerate: true, request: PROMPT,
    });
  });

  test('MS20-09: Apply the proposal to populate the constraint form', async ({ page }) => {
    const dialog = await openDialog(page);
    await mockProposal(page, proposal());
    await submit(dialog, PROMPT);
    await dialog.locator('.constraint-ai-proposal .use-proposal-button').click();
    await expect(dialog.locator('.constraint-ai-proposal')).toHaveCount(0);
    await expect(dialog.locator('#constraint-value')).toHaveValue('18');
    await expect(dialog.locator('.constraint-preview')).toContainText(`${ENTITY}.${FIELD}`);
    await expect(dialog.locator('.constraint-preview')).toContainText('18');
  });

  test('MS20-10: Verify the proposed field, operator and value in the form', async ({ page }) => {
    const dialog = await openDialog(page);
    await mockProposal(page, proposal());
    await submit(dialog, PROMPT);
    await dialog.locator('.constraint-ai-proposal .use-proposal-button').click();
    const fieldCard = dialog.locator('.field-grid app-choice-card').filter({ hasText: FIELD });
    const operatorCard = dialog.locator('.operator-grid app-choice-card')
      .filter({ hasText: 'Greater or equal' });
    await expect(fieldCard.locator('button.choice-card')).toHaveClass(/selected/);
    await expect(operatorCard.locator('button.choice-card')).toHaveClass(/selected/);
    await expect(dialog.locator('#constraint-value')).toHaveValue('18');
    await expect(dialog.locator('.constraint-preview')).toContainText(
      `${ENTITY}.${FIELD} >= 18`,
    );
  });

  test('MS20-11: Edit only the proposed value without changing field or operator', async ({ page }) => {
    const dialog = await openDialog(page);
    await mockProposal(page, proposal());
    await submit(dialog, PROMPT);
    await dialog.locator('.constraint-ai-proposal .use-proposal-button').click();
    const fieldCard = dialog.locator('.field-grid app-choice-card').filter({ hasText: FIELD });
    const operatorCard = dialog.locator('.operator-grid app-choice-card')
      .filter({ hasText: 'Greater or equal' });
    await dialog.locator('#constraint-value').fill('25');
    await expect(dialog.locator('#constraint-value')).toHaveValue('25');
    await expect(fieldCard.locator('button.choice-card')).toHaveClass(/selected/);
    await expect(operatorCard.locator('button.choice-card')).toHaveClass(/selected/);
    await expect(dialog.locator('.constraint-preview')).toContainText(
      `${ENTITY}.${FIELD} >= 25`,
    );
  });

  test('MS20-12: Record acceptance of the AI proposal', async ({ page }) => {
    const s = currentScenario();
    const dialog = await openDialog(page);
    await mockProposal(page, proposal(RULE, 'ms20-accepted'));
    await page.route(`**${ACTIVITY}`, (route) => route.fulfill({
      status: 200, contentType: 'application/json', body: JSON.stringify({}),
    }));
    await submit(dialog, PROMPT);
    const activityPromise = page.waitForRequest((r) =>
      r.method() === 'POST' && new URL(r.url()).pathname.endsWith(ACTIVITY),
    );
    await dialog.locator('.constraint-ai-proposal .use-proposal-button').click();
    const activity = (await activityPromise).postDataJSON();
    expect(activity).toMatchObject({
      data_model_id: s.modelId, proposal_type: 'constraint',
      proposal_id: 'ms20-accepted', action: 'ACCEPTED',
    });
  });

  test('MS20-13: Save the reviewed constraint and verify persistence', async ({ page }) => {
    const dialog = await openDialog(page);
    await mockProposal(page, proposal(RULE, 'ms20-persisted'));
    await submit(dialog, PROMPT);
    await dialog.locator('.constraint-ai-proposal .use-proposal-button').click();
    await dialog.locator('#constraint-value').fill('22');
    const save = dialog.locator('.save-button');
    await expect(save).toBeEnabled();
    await save.click();
    await expect(dialog).toBeHidden({ timeout: 30_000 });

    await openInspector(page);
    let row = rowFor(page);
    await expect(row).toHaveCount(1);
    await expect(row.locator('.constraint-value')).toHaveText('22');
    await expect(row.locator('.constraint-operator')).toHaveText('>=');

    const s = currentScenario();
    await page.goto(`/workspace/${s.modelId}/model-studio`);
    await openInspector(page);
    row = rowFor(page);
    await expect(row).toHaveCount(1);
    await expect(row.locator('.constraint-value')).toHaveText('22');
    await expect(row.locator('.constraint-operator')).toHaveText('>=');
  });
});
