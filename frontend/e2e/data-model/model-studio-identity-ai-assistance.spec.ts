/**
 * MS18 - Identity AI Assistance E2E
 * Independent model per scenario; deterministic AI endpoint responses.
 */
import { test, expect, Browser, BrowserContext, Page, Locator } from '@playwright/test';
import { randomUUID } from 'node:crypto';
import { getE2EEnvironment } from '../support/e2e-environment';

const env = getE2EEnvironment('development');
const CAP = '/api/v1/ai/capabilities';
const PROPOSE = '/api/v1/ai/identity/propose';
const ACTIVITY = '/api/v1/ai/proposals/activity';
const ENTITY = 'Customer';
const F1 = 'CUSTOMER_ID';
const F2 = 'CUSTOMER_CODE';
const P1 = `Use ${F1} as the unique identity for this entity.`;
const P2 = `Use ${F1} and ${F2} as the identity for this entity.`;

type Proposal = {
  proposal_id: string;
  status: 'PROPOSE' | 'CLARIFY' | 'UNSUPPORTED';
  message: string;
  proposal: { fields: string[] } | null;
};
type Scenario = { modelId: string; modelName: string };

let ctx: BrowserContext | undefined;
let current: Scenario | undefined;
let modelName: string | undefined;

function scenario(): Scenario {
  if (!current) throw new Error('MS18 scenario was not initialized.');
  return current;
}
function response(fields: string[], id = 'ms18-proposal-001'): Proposal {
  return {
    proposal_id: id,
    status: 'PROPOSE',
    message: 'Review the proposed identity fields.',
    proposal: { fields },
  };
}

async function createModel(page: Page): Promise<Scenario> {
  const suffix = `${Date.now()}-${randomUUID().slice(0, 8)}`;
  const name = `FORGE MS18 E2E ${suffix}`;
  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();
  await page.locator('.create-dataModel-card').click();
  const dialog = page.getByRole('dialog', { name: 'New Data Model' });
  await expect(dialog).toBeVisible();
  await page.locator('#data-model-name').fill(name);
  await page.locator('#data-model-description').fill(`MS18 isolated scenario ${suffix}`);
  await dialog.locator('button.save-button').click();
  await expect(page).toHaveURL(/\/workspace\/[^/]+\/model-studio$/, { timeout: 30_000 });
  const match = page.url().match(/\/workspace\/([^/]+)\/model-studio$/);
  expect(match).not.toBeNull();
  return { modelId: match![1], modelName: name };
}

async function addEntity(page: Page, modelId: string): Promise<void> {
  await page.goto(`/workspace/${modelId}/model-studio`);
  await page.locator('app-specification-entry-panel')
    .getByRole('button', { name: /Add Entity/ }).click();
  const dialog = page.getByRole('dialog', { name: 'Add Entity', exact: true });
  await expect(dialog).toBeVisible();
  await dialog.locator('#entity-name').fill(ENTITY);
  await dialog.locator('#entity-description').fill('Customer master record for MS18.');
  const population = dialog.locator('#entity-population');
  if (await population.count()) await population.fill('100');
  await dialog.getByRole('button', { name: 'Add Entity', exact: true }).click();
  await expect(dialog).toBeHidden({ timeout: 30_000 });
}

async function openFieldDialog(page: Page, modelId: string): Promise<Locator> {
  await page.goto(`/workspace/${modelId}/model-studio`);
  const node = page.locator('app-model-studio-entity-node').filter({ hasText: ENTITY });
  await expect(node).toHaveCount(1);
  await node.click();
  const inspector = page.locator('app-model-studio-entity-inspector');
  await inspector.getByRole('button', { name: 'Fields', exact: true }).click();
  const add = inspector.locator(
    'app-inspector-fields .inspector-action, app-inspector-fields .empty-action',
  );
  await expect(add).toBeVisible();
  await add.click();
  const dialog = page.getByRole('dialog', { name: 'Add Field', exact: true });
  await expect(dialog).toBeVisible();
  return dialog;
}

async function addIdentifierField(page: Page, modelId: string, name: string): Promise<void> {
  const dialog = await openFieldDialog(page, modelId);
  await dialog.locator('#field-name').fill(name);
  await dialog.getByText('Unique ID', { exact: true }).click();
  await expect(dialog.getByText('Sequential IDs', { exact: true })).toBeVisible();
  const promise = page.waitForResponse((r) =>
    r.request().method() === 'POST' &&
    new URL(r.url()).pathname.endsWith(
      `/data-models/${modelId}/specification/entities/${encodeURIComponent(ENTITY)}/fields`,
    ),
  );
  await dialog.locator('.save-button').click();
  const result = await promise;
  const body = await result.text();
  expect(result.status(), body).toBe(201);
  await expect(dialog).toBeHidden({ timeout: 30_000 });
}

async function prepare(browser: Browser): Promise<void> {
  ctx = await browser.newContext({ baseURL: env.frontendBaseURL, storageState: env.authStatePath });
  const page = await ctx.newPage();
  const created = await createModel(page);
  current = created;
  modelName = created.modelName;
  await addEntity(page, created.modelId);
  await addIdentifierField(page, created.modelId, F1);
  await addIdentifierField(page, created.modelId, F2);
  await page.close();
}

async function cleanup(): Promise<void> {
  if (!ctx || !modelName) return;
  const page = await ctx.newPage();
  try {
    await page.goto('/workspace');
    await expect(page.locator('app-workspace')).toBeVisible();
    const card = page.locator('.dataModel-card').filter({
      has: page.getByRole('heading', { name: modelName, exact: true }),
    });
    const count = await card.count();
    if (!count) return;
    expect(count, 'Cleanup must identify exactly one MS18-owned model').toBe(1);
    await card.getByRole('button', { name: 'Data Model actions' }).click();
    const menu = card.getByRole('menu');
    await expect(menu).toBeVisible();
    await menu.getByRole('menuitem', { name: /Edit/ }).click();
    const edit = page.getByRole('dialog', { name: 'Edit Data Model' });
    await expect(edit).toBeVisible();
    await edit.locator('button.delete-button').click();
    const confirm = page.getByRole('dialog', { name: 'Delete this Data Model?' });
    await expect(confirm).toContainText(modelName);
    await confirm.locator('button.confirm-button').click();
    await expect(card).toHaveCount(0, { timeout: 30_000 });
  } finally {
    await page.close();
  }
}

async function mockCapability(page: Page, available = true): Promise<void> {
  await page.route(`**${CAP}`, (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({
      available, provider: 'ms18-e2e', mode: 'mock',
      model: available ? 'ms18-e2e-model' : null,
      message: available ? 'FORGE AI identity authoring is available.' : 'FORGE AI is currently unavailable.',
    }),
  }));
}

async function openIdentity(page: Page, modelId: string, available = true) {
  await mockCapability(page, available);
  await page.goto(`/workspace/${modelId}/model-studio`);
  const node = page.locator('app-model-studio-entity-node').filter({ hasText: ENTITY });
  await expect(node).toHaveCount(1);
  await node.click();
  const inspector = page.locator('app-model-studio-entity-inspector');
  await inspector.getByRole('button', { name: 'Keys', exact: true }).click();
  await expect(inspector.locator('app-inspector-keys')).toBeVisible();
  await inspector.getByRole('button', { name: /Add Identity|Edit Identity/ }).click();
  const dialog = page.getByRole('dialog', { name: /Add Entity Identity|Edit Entity Identity/ });
  await expect(dialog).toBeVisible();
  await expect(dialog.locator('app-identity-ai-assist-panel')).toBeVisible();
  return { dialog, inspector };
}
function prompt(dialog: Locator): Locator {
  return dialog.locator('app-identity-ai-assist-panel textarea');
}
function generate(dialog: Locator): Locator {
  return dialog.locator('app-identity-ai-assist-panel .generate-button');
}
async function mockProposal(page: Page, value: Proposal): Promise<void> {
  await page.route(`**${PROPOSE}`, (route) => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify(value),
  }));
}
async function submit(dialog: Locator, value: string): Promise<void> {
  await prompt(dialog).fill(value);
  await generate(dialog).click();
}
async function selected(dialog: Locator, fields: string[]): Promise<void> {
  const chips = dialog.locator('.selected-fields .field-chip');
  await expect(chips).toHaveCount(fields.length);
  for (let i = 0; i < fields.length; i++) await expect(chips.nth(i)).toHaveText(fields[i]);
}
async function authHeaders(page: Page): Promise<Record<string, string>> {
  const session = await page.evaluate(() => {
    const raw = localStorage.getItem('forge.auth.session');
    if (!raw) return null;
    try {
      const parsed = JSON.parse(raw);
      return { accessToken: parsed.accessToken, tokenType: parsed.tokenType };
    } catch { return null; }
  });
  expect(session?.accessToken).toBeTruthy();
  expect(session?.tokenType).toBe('Bearer');
  return { Authorization: `${session!.tokenType} ${session!.accessToken}` };
}
async function persisted(page: Page, modelId: string): Promise<string[] | undefined> {
  const origin = new URL(page.url()).origin;
  const r = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/specification`,
    { headers: await authHeaders(page) },
  );
  expect(r.status()).toBe(200);
  const spec = await r.json() as {
    entities: Array<{ name: string; identity?: { fields?: string[] } }>;
  };
  return spec.entities.find((e) => e.name === ENTITY)?.identity?.fields;
}
async function save(page: Page, dialog: Locator, modelId: string): Promise<void> {
  const path = `/api/v1/data-models/${modelId}/specification/entities/${encodeURIComponent(ENTITY)}/identity`;
  const promise = page.waitForResponse((r) =>
    r.request().method() === 'PUT' && new URL(r.url()).pathname === path,
  );
  await dialog.locator('button.save-button').click();
  const r = await promise;
  const body = await r.text();
  expect(r.status(), body).toBe(200);
  await expect(dialog).toBeHidden();
}

test.describe('MS18 - Identity AI assistance', () => {
  test.describe.configure({ timeout: 600_000 });
  test.beforeEach(async ({ browser }) => {
    current = undefined; modelName = undefined; ctx = undefined;
    await prepare(browser);
  });
  test.afterEach(async () => {
    try { await cleanup(); }
    finally {
      await ctx?.close();
      ctx = undefined; current = undefined; modelName = undefined;
    }
  });

  test('MS18-01: Check AI capability and display availability', async ({ page }) => {
    const { dialog } = await openIdentity(page, scenario().modelId);
    await expect(dialog.locator('.llm-status')).toContainText('Online');
    await expect(prompt(dialog)).toBeEnabled();
    await expect(generate(dialog)).toBeVisible();
  });

  test('MS18-02: Disable prompt and examples when AI is unavailable', async ({ page }) => {
    const { dialog } = await openIdentity(page, scenario().modelId, false);
    await expect(dialog.locator('.llm-status')).toContainText('Offline');
    await expect(prompt(dialog)).toBeDisabled();
    await expect(generate(dialog)).toBeDisabled();
    const examples = dialog.locator('.example-select-button');
    await expect(examples).toHaveCount(3);
    for (let i = 0; i < await examples.count(); i++) await expect(examples.nth(i)).toBeDisabled();
  });

  test('MS18-03: Submit single-identity example', async ({ page }) => {
    const s = scenario();
    const { dialog } = await openIdentity(page, s.modelId);
    await mockProposal(page, response([F1]));
    const example = dialog.locator('.example-button').filter({ hasText: 'Single-field identity' });
    await example.locator('.example-select-button').click();
    await expect(prompt(dialog)).toHaveValue('Use <field_1> as the unique identity for this entity.');
    const req = page.waitForRequest((r) => r.method() === 'POST' && new URL(r.url()).pathname.endsWith(PROPOSE));
    await generate(dialog).click();
    const body = (await req).postDataJSON();
    expect(body).toMatchObject({
      data_model_id: s.modelId, regenerate: false, mode: 'EDIT',
      entity_name: ENTITY,
      request: 'Use <field_1> as the unique identity for this entity.',
      existing_identity: { fields: [F1] },
    });
  });

  test('MS18-04: Submit composite-identity example', async ({ page }) => {
    const s = scenario();
    const { dialog } = await openIdentity(page, s.modelId);
    await mockProposal(page, response([F1, F2]));
    const example = dialog.locator('.example-button').filter({ hasText: 'Composite identity' });
    await example.locator('.example-select-button').click();
    await expect(prompt(dialog)).toHaveValue('Use <field_1> and <field_2> as the identity for this entity.');
    const req = page.waitForRequest((r) => r.method() === 'POST' && new URL(r.url()).pathname.endsWith(PROPOSE));
    await generate(dialog).click();
    expect((await req).postDataJSON()).toMatchObject({
      data_model_id: s.modelId, regenerate: false, mode: 'EDIT',
      entity_name: ENTITY,
      request: 'Use <field_1> and <field_2> as the identity for this entity.',
      existing_identity: { fields: [F1] },
    });
  });

  test('MS18-05: Block submission of an empty prompt', async ({ page }) => {
    const { dialog } = await openIdentity(page, scenario().modelId);
    let count = 0;
    await page.route(`**${PROPOSE}`, async (route) => {
      count++;
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(response([F1])) });
    });
    await expect(prompt(dialog)).toHaveValue('');
    await expect(generate(dialog)).toBeDisabled();
    expect(count).toBe(0);
  });

  test('MS18-06: Generate and display a proposal', async ({ page }) => {
    const { dialog } = await openIdentity(page, scenario().modelId);
    await mockProposal(page, response([F1]));
    await submit(dialog, P1);
    await expect(dialog.locator('.proposal-result')).toContainText(F1);
    await expect(dialog.locator('.proposal-result')).toContainText('Single-field identity');
  });

  test('MS18-07: Display the proposed single field', async ({ page }) => {
    const { dialog } = await openIdentity(page, scenario().modelId);
    await mockProposal(page, response([F1]));
    await submit(dialog, P1);
    const chips = dialog.locator('.proposal-result .proposed-fields .field-chip');
    await expect(chips).toHaveCount(1);
    await expect(chips.first()).toHaveText(F1);
  });

  test('MS18-08: Display composite proposal fields in order', async ({ page }) => {
    const { dialog } = await openIdentity(page, scenario().modelId);
    await mockProposal(page, response([F1, F2]));
    await submit(dialog, P2);
    const chips = dialog.locator('.proposal-result .proposed-fields .field-chip');
    await expect(chips).toHaveCount(2);
    await expect(chips.nth(0)).toHaveText(F1);
    await expect(chips.nth(1)).toHaveText(F2);
    await expect(dialog.locator('.proposal-result')).toContainText('Composite identity');
  });

  test('MS18-09: Display CLARIFY response', async ({ page }) => {
    const { dialog } = await openIdentity(page, scenario().modelId);
    await mockProposal(page, {
      proposal_id: 'ms18-clarify-001', status: 'CLARIFY',
      message: 'Please identify which existing fields should form the identity.',
      proposal: null,
    });
    await submit(dialog, 'Create a suitable identity.');
    await expect(dialog.locator('.clarify-result')).toContainText('Please identify which existing fields');
  });

  test('MS18-10: Explain UNSUPPORTED response', async ({ page }) => {
    const { dialog } = await openIdentity(page, scenario().modelId);
    await mockProposal(page, {
      proposal_id: 'ms18-unsupported-001', status: 'UNSUPPORTED',
      message: 'This request is outside identity authoring.', proposal: null,
    });
    await submit(dialog, 'Create a predictive identity that changes over time.');
    await expect(dialog.locator('.unsupported-result')).toContainText('This request is outside identity authoring.');
  });

  test('MS18-11: Display AI error and retain manual identity editing', async ({ page }) => {
    const { dialog } = await openIdentity(page, scenario().modelId);
    let count = 0;
    await page.route(`**${PROPOSE}`, async (route) => {
      count++;
      await route.fulfill({
        status: 503, contentType: 'application/json',
        body: JSON.stringify({ detail: 'AI service temporarily unavailable.' }),
      });
    });
    await submit(dialog, P1);
    await expect(dialog.locator('.error-result')).toContainText('FORGE AI could not generate an identity proposal');
    await expect(generate(dialog)).toBeEnabled();
    await expect(dialog.locator('.field-option')).toHaveCount(2);
    expect(count).toBe(1);
  });

  test('MS18-12: Regenerate proposal', async ({ page }) => {
    const s = scenario();
    const { dialog } = await openIdentity(page, s.modelId);
    const bodies: Record<string, unknown>[] = [];
    let n = 0;
    await page.route(`**${PROPOSE}`, async (route) => {
      n++;
      bodies.push(route.request().postDataJSON());
      await route.fulfill({
        status: 200, contentType: 'application/json',
        body: JSON.stringify(response(n === 1 ? [F1] : [F2, F1], `ms18-${n}`)),
      });
    });
    await submit(dialog, P1);
    await expect(dialog.locator('.proposal-result')).toContainText(F1);
    await dialog.locator('.proposal-actions .secondary-button').click();
    await expect(dialog.locator('.proposal-result .proposed-fields .field-chip').first()).toHaveText(F2);
    expect(bodies).toHaveLength(2);
    expect(bodies[0]).toMatchObject({
      data_model_id: s.modelId, regenerate: false, mode: 'EDIT',
      request: P1, existing_identity: { fields: [F1] },
    });
    expect(bodies[1]).toMatchObject({
      data_model_id: s.modelId, regenerate: true, mode: 'EDIT',
      request: P1, existing_identity: { fields: [F1] },
    });
  });

  test('MS18-13: Apply proposal and update selected fields', async ({ page }) => {
    const { dialog } = await openIdentity(page, scenario().modelId);
    await mockProposal(page, response([F1, F2]));
    await submit(dialog, P2);
    await dialog.locator('.proposal-actions .primary-button').click();
    await selected(dialog, [F1, F2]);
  });

  test('MS18-14: Record acceptance activity', async ({ page }) => {
    const s = scenario();
    const id = 'ms18-accepted-001';
    const { dialog } = await openIdentity(page, s.modelId);
    await mockProposal(page, response([F1], id));
    await submit(dialog, P1);
    const req = page.waitForRequest((r) => r.method() === 'POST' && new URL(r.url()).pathname.endsWith(ACTIVITY));
    const res = page.waitForResponse((r) => r.request().method() === 'POST' && new URL(r.url()).pathname.endsWith(ACTIVITY));
    await dialog.locator('.proposal-actions .primary-button').click();
    expect((await req).postDataJSON()).toEqual({
      data_model_id: s.modelId, proposal_type: 'identity', proposal_id: id, action: 'ACCEPTED',
    });
    expect((await res).status()).toBe(204);
  });

  test('MS18-15: Save reviewed identity and verify persistence', async ({ page }) => {
    const s = scenario();
    const { dialog } = await openIdentity(page, s.modelId);
    await mockProposal(page, response([F1, F2]));
    await submit(dialog, P2);
    await dialog.locator('.proposal-actions .primary-button').click();
    await selected(dialog, [F1, F2]);
    await save(page, dialog, s.modelId);
    expect(await persisted(page, s.modelId)).toEqual([F1, F2]);
  });

  test('MS18-16: Cancel after applying proposal without persisting it', async ({ page }) => {
    const s = scenario();
    const { dialog } = await openIdentity(page, s.modelId);
    expect(await persisted(page, s.modelId)).toEqual([F1]);
    await mockProposal(page, response([F1, F2]));
    await submit(dialog, P2);
    await dialog.locator('.proposal-actions .primary-button').click();
    await selected(dialog, [F1, F2]);
    await dialog.locator('button.cancel-button').click();
    await expect(dialog).toBeHidden();
    expect(await persisted(page, s.modelId)).toEqual([F1]);
  });
});
