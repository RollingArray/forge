/**
 * FORGE MS15 - Field Constraints E2E
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Verify field constraint authoring, API validation, editing,
 * cancellation, deletion and persistence in Model Studio.
 */

import {
  test,
  expect,
  Browser,
  BrowserContext,
  Page,
  Locator,
} from '@playwright/test';
import { randomUUID } from 'node:crypto';
import { getE2EEnvironment } from '../support/e2e-environment';

const ENTITY = 'TestRecord';
const TARGET_ROWS = 12;
const INTEGER_FIELD = 'INTEGER_UNIFORM';
const INITIAL_VALUE = '15';
const UPDATED_VALUE = '16';

const environment = getE2EEnvironment('development');

interface Scenario {
  modelId: string;
  modelName: string;
}

let setupContext: BrowserContext | undefined;
let scenario: Scenario | undefined;
let createdModelName: string | undefined;

function requireScenario(): Scenario {
  if (!scenario) {
    throw new Error('MS15 field-constraint scenario was not initialized.');
  }
  return scenario;
}

function fieldCsv(
  field: string,
  type: string,
  options: Record<string, string> = {},
): string {
  const columns = [
    'entity',
    'field',
    'type',
    'identity_position',
    'identity_strategy',
    'generation_strategy',
    'distribution',
    'generator',
    'minimum',
    'maximum',
    'minimum_length',
    'maximum_length',
    'character_set',
    'pattern',
    'semantic_description',
    'semantic_mode',
    'values',
  ];

  const values: Record<string, string> = {
    entity: ENTITY,
    field,
    type,
    ...options,
  };

  return columns.map((column) => {
    const value = values[column] ?? '';
    return /[",\r\n]/.test(value)
      ? `"${value.replace(/"/g, '""')}"`
      : value;
  }).join(',');
}

async function createScenarioModel(page: Page): Promise<Scenario> {
  const uniqueId = `${Date.now()}-${randomUUID().slice(0, 8)}`;
  const modelName = `FORGE MS15 E2E ${uniqueId}`;

  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();

  await page.locator('.create-dataModel-card').click();

  const dialog = page.getByRole('dialog', {
    name: 'New Data Model',
  });

  await expect(dialog).toBeVisible();

  await page.locator('#data-model-name').fill(modelName);
  await page.locator('#data-model-description').fill(
    `MS15 field constraint E2E scenario ${uniqueId}`,
  );

  const saveButton = dialog.locator('button.save-button');
  await expect(saveButton).toBeEnabled();
  await saveButton.click();

  await expect(page).toHaveURL(
    /\/workspace\/[^/]+\/model-studio$/,
    { timeout: 30_000 },
  );

  const match = page.url().match(
    /\/workspace\/([^/]+)\/model-studio$/,
  );

  expect(match, 'Expected model ID in Model Studio URL').not.toBeNull();

  return {
    modelId: match![1],
    modelName,
  };
}

async function importSpecification(
  page: Page,
  modelId: string,
): Promise<void> {
  await page.getByRole('button', {
    name: /CSV Specification/,
  }).click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/specification-wizard$`),
  );

  await page.getByRole('tab', {
    name: 'Entities',
    exact: true,
  }).click();

  await page.locator('#csv-section-input').fill([
    'entity,description,population_count,population_scaling',
    `${ENTITY},MS15 constraint test entity,${TARGET_ROWS},FIXED`,
  ].join('\n'));

  await page.getByRole('tab', {
    name: 'Fields & Keys',
    exact: true,
  }).click();

  const fields = [
    [
      'entity', 'field', 'type', 'identity_position',
      'identity_strategy', 'generation_strategy', 'distribution',
      'generator', 'minimum', 'maximum', 'minimum_length',
      'maximum_length', 'character_set', 'pattern',
      'semantic_description', 'semantic_mode', 'values',
    ].join(','),

    fieldCsv('RECORD_ID', 'IDENTIFIER', {
      identity_position: '1',
      identity_strategy: 'SEQUENTIAL_ID',
    }),

    fieldCsv(INTEGER_FIELD, 'INTEGER', {
      generation_strategy: 'RANDOM',
      distribution: 'UNIFORM',
      minimum: '10',
      maximum: '20',
    }),

    fieldCsv('DECIMAL_UNIFORM', 'DECIMAL', {
      generation_strategy: 'RANDOM',
      distribution: 'UNIFORM',
      minimum: '1.00',
      maximum: '9.99',
    }),

    fieldCsv('PRODUCT_TIER', 'CATEGORICAL', {
      generation_strategy: 'RANDOM',
      distribution: 'CATEGORICAL',
      values: '["Gold"]',
    }),
  ];

  await page.locator('#csv-section-input').fill(fields.join('\n'));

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

  await page.goto(`/workspace/${modelId}/model-studio`);

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/model-studio$`),
    { timeout: 60_000 },
  );
}

async function apiHeaders(page: Page): Promise<Record<string, string>> {
  const session = await page.evaluate(() => {
    const stored = localStorage.getItem('forge.auth.session');

    if (!stored) {
      return null;
    }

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

async function openConstraintsInspector(page: Page): Promise<void> {
  const entityNode = page.locator('app-model-studio-entity-node').filter({
    hasText: ENTITY,
  });

  await expect(entityNode).toHaveCount(1);
  await entityNode.click();

  const inspector = page.locator('app-model-studio-entity-inspector');
  await expect(inspector).toBeVisible();

  await inspector.getByRole('button', {
    name: /Constraints/,
  }).click();

  await expect(
    inspector.locator('app-inspector-constraints'),
  ).toBeVisible();
}

async function openAddConstraintDialog(page: Page): Promise<void> {
  const inspector = page.locator('app-model-studio-entity-inspector');

  const addButton = inspector.locator(
    'app-inspector-constraints .inspector-action, ' +
    'app-inspector-constraints .empty-action',
  );

  await expect(addButton).toBeVisible();
  await addButton.click();

  await expect(
    page.getByRole('dialog', {
      name: 'Add Constraint',
    }),
  ).toBeVisible();
}

async function prepareScenario(browser: Browser): Promise<void> {
  setupContext = await browser.newContext({
    baseURL: environment.frontendBaseURL,
    storageState: environment.authStatePath,
  });

  const page = await setupContext.newPage();
  try {
    const model = await createScenarioModel(page);
    scenario = model;
    createdModelName = model.modelName;
    await importSpecification(page, model.modelId);
  } finally {
    await page.close();
  }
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

    expect(count, 'Cleanup must identify exactly one MS15-owned model').toBe(1);

    const actionsButton = card.getByRole('button', {
      name: 'Data Model actions',
    });
    await expect(actionsButton).toBeVisible();
    await actionsButton.click();

    const menu = card.getByRole('menu');
    await expect(menu).toBeVisible();
    await menu.getByRole('menuitem', { name: /Edit/ }).click();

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

async function createConstraintViaApi(
  page: Page,
  modelId: string,
  field: string,
  operator: string,
  value: string,
): Promise<void> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.post(
    `${origin}/api/v1/data-models/${modelId}/specification/constraints`,
    {
      headers: await apiHeaders(page),
      data: { entity: ENTITY, field, operator, value },
    },
  );
  expect(
    response.status(),
    `Could not create ${field} ${operator} ${value}: ${await response.text()}`,
  ).toBe(201);
}

async function updateConstraintViaApi(
  page: Page,
  modelId: string,
  field: string,
  operator: string,
  oldValue: string,
  newValue: string,
): Promise<void> {
  const origin = new URL(page.url()).origin;
  const existing = { entity: ENTITY, field, operator, value: oldValue };
  const constraint = { entity: ENTITY, field, operator, value: newValue };
  const response = await page.context().request.put(
    `${origin}/api/v1/data-models/${modelId}/specification/constraints`,
    {
      headers: await apiHeaders(page),
      data: { existing, constraint },
    },
  );
  expect(
    response.status(),
    `Could not update constraint: ${await response.text()}`,
  ).toBe(200);
}

function constraintRow(page: Page, field: string) {
  return page.locator(
    'app-inspector-constraints app-inspector-row',
  ).filter({
    has: page.locator('.constraint-field', {
      hasText: `${ENTITY}.${field}`,
    }),
  });
}

async function openConstraintEdit(
  page: Page,
  field: string,
): Promise<Locator> {
  const row = constraintRow(page, field);
  await expect(row).toHaveCount(1);
  await row.locator(
    'button.inspector-row-edit[aria-label="Edit"]',
  ).click();
  const dialog = page.getByRole('dialog', { name: 'Edit Constraint' });
  await expect(dialog).toBeVisible();
  return dialog;
}

interface ConstraintRule {
  rule_id: string;
  category: string;
  status: string;
  evaluated?: boolean;
  details?: Record<string, unknown>;
}

interface ValidationReport {
  data_model_id: string;
  job_id: string;
  validation: {
    evidence?: {
      rule_results?: ConstraintRule[];
      constraints?: {
        constraints_checked?: number;
        constraints?: Record<string, Record<string, unknown>>;
        rows_checked?: number;
        violation_count?: number;
      };
    };
  } | null;
}

async function startGeneration(
  page: Page,
  modelId: string,
  initializeWorkflow: boolean,
): Promise<string> {
  if (initializeWorkflow) {
    await page.goto(`/workspace/${modelId}/model-studio`);
    await page.getByRole('button', {
      name: 'Continue to Validation',
      exact: true,
    }).click();

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelId}/model-validation$`),
    );
    await expect(
      page.getByText('Ready for Population', { exact: true }),
    ).toBeVisible({ timeout: 60_000 });

    await page.getByRole('button', {
      name: 'Continue to Population',
      exact: true,
    }).click();
    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelId}/data-model/population$`),
    );
    await expect(page.getByRole('heading', {
      name: 'Population Plan',
      exact: true,
    })).toBeVisible();
    await expect(page.locator('#population-target')).toBeVisible();

    await page.getByRole('button', {
      name: 'Review & Accept Plan',
      exact: true,
    }).click();
  } else {
    await page.goto(`/workspace/${modelId}/data-model/generate`);
  }

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/data-model/generate$`),
    { timeout: 60_000 },
  );
  await page.getByRole('button', {
    name: 'Start Generation',
    exact: true,
  }).click();

  await expect(
    page.getByText('Generation completed', { exact: true }),
  ).toBeVisible({ timeout: 240_000 });
  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/data-model/generate/[^/]+$`),
    { timeout: 60_000 },
  );

  const match = page.url().match(/\/data-model\/generate\/([^/]+)$/);
  expect(match, 'Expected generation job ID in URL').not.toBeNull();
  return match![1];
}

async function runGenerationValidation(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<ValidationReport> {
  const origin = new URL(page.url()).origin;
  const headers = await apiHeaders(page);
  const endpoint =
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}/validation`;

  const startResponse = await page.context().request.post(endpoint, {
    headers,
    data: {},
  });
  expect(
    startResponse.ok(),
    `Could not queue validation: ${await startResponse.text()}`,
  ).toBe(true);

  let terminalStatus = '';
  await expect.poll(async () => {
    const statusResponse = await page.context().request.get(
      `${endpoint}/status`,
      { headers },
    );
    expect(
      statusResponse.status(),
      `Validation status request failed: ${await statusResponse.text()}`,
    ).toBe(200);
    const status = await statusResponse.json() as {
      status: string;
      error?: string | null;
    };
    terminalStatus = status.status;
    return terminalStatus;
  }, {
    message: `Validation did not finish for generation job ${jobId}`,
    timeout: 240_000,
    intervals: [1_000, 2_000, 5_000],
  }).toMatch(/^(COMPLETED|FAILED)$/);

  expect(
    terminalStatus,
    `Validation failed for generation job ${jobId}`,
  ).toBe('COMPLETED');

  const reportResponse = await page.context().request.get(endpoint, { headers });
  expect(
    reportResponse.status(),
    `Validation report request failed: ${await reportResponse.text()}`,
  ).toBe(200);
  const report = await reportResponse.json() as ValidationReport;
  expect(report.data_model_id).toBe(modelId);
  expect(report.job_id).toBe(jobId);
  expect(report.validation).not.toBeNull();
  return report;
}

async function runConstraintEvaluation(
  page: Page,
  modelId: string,
  field: string,
  operator: string,
  passValue: string,
  failValue: string,
): Promise<{ passing: ValidationReport; failing: ValidationReport }> {
  await createConstraintViaApi(page, modelId, field, operator, passValue);
  const firstJobId = await startGeneration(page, modelId, true);
  const passing = await runGenerationValidation(page, modelId, firstJobId);
  assertConstraintOutcome(passing, 'PASSED', 0);

  await updateConstraintViaApi(
    page,
    modelId,
    field,
    operator,
    passValue,
    failValue,
  );
  const secondJobId = await startGeneration(page, modelId, false);
  const failing = await runGenerationValidation(page, modelId, secondJobId);
  assertConstraintOutcome(failing, 'FAILED', 1);
  return { passing, failing };
}

function assertConstraintOutcome(
  report: ValidationReport,
  expectedStatus: 'PASSED' | 'FAILED',
  expectedViolationMinimum: number,
): void {
  const rules = report.validation?.evidence?.rule_results ?? [];
  const rule = rules.find((item) => item.category === 'CONSTRAINT');
  expect(rule, 'Expected a constraint rule in validation evidence').toBeTruthy();
  expect(rule!.status).toBe(expectedStatus);
  expect(rule!.evaluated).toBe(true);

  const details = rule!.details ?? {};
  expect(Number(details.rows_checked)).toBe(TARGET_ROWS);
  expect(Number(details.missing_field_count ?? 0)).toBe(0);
  expect(Number(details.evaluation_error_count ?? 0)).toBe(0);
  if (expectedViolationMinimum === 0) {
    expect(Number(details.violation_count)).toBe(0);
  } else {
    expect(Number(details.violation_count)).toBeGreaterThanOrEqual(
      expectedViolationMinimum,
    );
  }
}

async function selectConstraintField(
  dialog: Locator,
  field: string,
): Promise<void> {
  const fieldCard = dialog.locator('.field-grid app-choice-card').filter({
    hasText: field,
  });
  await expect(fieldCard).toBeVisible();
  await fieldCard.locator('button.choice-card').click();
  await expect(fieldCard.locator('button.choice-card')).toHaveClass(/selected/);
}

async function selectGreaterThanOperator(
  dialog: Locator,
): Promise<void> {
  const operatorCard = dialog.locator(
    '.operator-grid app-choice-card',
  ).filter({ hasText: 'Greater than' });
  await expect(operatorCard).toBeVisible();
  await operatorCard.locator('button.choice-card').click();
}

test.describe('MS15 - Field constraints', () => {
  test.describe.configure({ timeout: 600_000 });

  // Match the established MS14 lifecycle: every scenario owns an isolated model.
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

  test('MS15-01: Open constraint dialog', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await openConstraintsInspector(page);
    await openAddConstraintDialog(page);
  });

  test('MS15-02: Select target field', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await openConstraintsInspector(page);
    await openAddConstraintDialog(page);
    const dialog = page.getByRole('dialog', { name: 'Add Constraint' });
    await selectConstraintField(dialog, INTEGER_FIELD);
  });

  test('MS15-03: Select comparison operator', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await openConstraintsInspector(page);
    await openAddConstraintDialog(page);
    const dialog = page.getByRole('dialog', { name: 'Add Constraint' });
    await selectConstraintField(dialog, INTEGER_FIELD);
    await selectGreaterThanOperator(dialog);
  });

  test('MS15-04: Enter comparison value', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await openConstraintsInspector(page);
    await openAddConstraintDialog(page);
    const dialog = page.getByRole('dialog', { name: 'Add Constraint' });
    await selectConstraintField(dialog, INTEGER_FIELD);
    await selectGreaterThanOperator(dialog);
    await dialog.locator('#constraint-value').fill(INITIAL_VALUE);
    await expect(dialog.locator('#constraint-value')).toHaveValue(INITIAL_VALUE);
  });

  test('MS15-05: Save valid constraint', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await openConstraintsInspector(page);
    await openAddConstraintDialog(page);
    const dialog = page.getByRole('dialog', { name: 'Add Constraint' });
    await selectConstraintField(dialog, INTEGER_FIELD);
    await selectGreaterThanOperator(dialog);
    await dialog.locator('#constraint-value').fill(INITIAL_VALUE);
    const saveButton = dialog.locator('.save-button');
    await expect(saveButton).toBeEnabled();
    await saveButton.click();
    await expect(dialog).toBeHidden();
    const row = constraintRow(page, INTEGER_FIELD);
    await expect(row).toHaveCount(1);
    await expect(row.locator('.constraint-value')).toHaveText(INITIAL_VALUE);
    await expect(row.locator('.constraint-operator')).toHaveText('>');
  });

  test('MS15-06: Reject a missing field through the API', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    const origin = new URL(page.url()).origin;
    const response = await page.context().request.post(
      `${origin}/api/v1/data-models/${current.modelId}/specification/constraints`,
      {
        headers: await apiHeaders(page),
        data: {
          entity: ENTITY,
          field: 'FIELD_THAT_DOES_NOT_EXIST',
          operator: '>=',
          value: '10',
        },
      },
    );
    expect(
      response.status(),
      `Missing-field request response: ${await response.text()}`,
    ).toBe(409);
  });

  test('MS15-07: Reject an incompatible operator through the API', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    const origin = new URL(page.url()).origin;
    const response = await page.context().request.post(
      `${origin}/api/v1/data-models/${current.modelId}/specification/constraints`,
      {
        headers: await apiHeaders(page),
        data: {
          entity: ENTITY,
          field: 'PRODUCT_TIER',
          operator: '>',
          value: 'Gold',
        },
      },
    );
    expect(
      response.status(),
      `Unsupported-operator response: ${await response.text()}`,
    ).toBe(409);
  });

  test('MS15-08: Edit existing constraint and verify populated values', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await createConstraintViaApi(
      page, current.modelId, INTEGER_FIELD, '>', INITIAL_VALUE,
    );
    await page.reload();
    await openConstraintsInspector(page);
    const dialog = await openConstraintEdit(page, INTEGER_FIELD);
    await expect(dialog.locator('#constraint-value')).toHaveValue(INITIAL_VALUE);
    await expect(dialog.getByLabel('Field locked')).toBeVisible();
    await expect(dialog.getByLabel('Comparison operator locked')).toBeVisible();
  });

  test('MS15-09: Verify field and operator remain locked during editing', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await createConstraintViaApi(
      page, current.modelId, INTEGER_FIELD, '>', INITIAL_VALUE,
    );
    await page.reload();
    await openConstraintsInspector(page);
    const dialog = await openConstraintEdit(page, INTEGER_FIELD);
    const fieldCard = dialog.locator('.field-grid app-choice-card').filter({
      hasText: INTEGER_FIELD,
    });
    const operatorCard = dialog.locator('.operator-grid app-choice-card').filter({
      hasText: 'Greater than',
    });
    await expect(fieldCard.locator('button.choice-card')).toBeDisabled();
    await expect(operatorCard.locator('button.choice-card')).toBeDisabled();
  });

  test('MS15-10: Update comparison value', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await createConstraintViaApi(
      page, current.modelId, INTEGER_FIELD, '>', INITIAL_VALUE,
    );
    await page.reload();
    await openConstraintsInspector(page);
    const dialog = await openConstraintEdit(page, INTEGER_FIELD);
    await dialog.locator('#constraint-value').fill(UPDATED_VALUE);
    await dialog.locator('.save-button').click();
    await expect(dialog).toBeHidden();
    const row = constraintRow(page, INTEGER_FIELD);
    await expect(row.locator('.constraint-value')).toHaveText(UPDATED_VALUE);
    await expect(row.locator('.constraint-operator')).toHaveText('>');
  });

  test('MS15-11: Cancel editing without changing the original constraint', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await createConstraintViaApi(
      page, current.modelId, INTEGER_FIELD, '>', UPDATED_VALUE,
    );
    await page.reload();
    await openConstraintsInspector(page);
    const dialog = await openConstraintEdit(page, INTEGER_FIELD);
    await dialog.locator('#constraint-value').fill('17');
    await dialog.locator('.cancel-button').click();
    await expect(dialog).toBeHidden();
    await expect(constraintRow(page, INTEGER_FIELD).locator('.constraint-value'))
      .toHaveText(UPDATED_VALUE);
  });

  test('MS15-12: Delete constraint', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await createConstraintViaApi(
      page, current.modelId, INTEGER_FIELD, '>', INITIAL_VALUE,
    );
    await page.reload();
    await openConstraintsInspector(page);
    const dialog = await openConstraintEdit(page, INTEGER_FIELD);
    const deleteButton = dialog.locator('button.delete-constraint-button');
    await expect(deleteButton).toBeVisible();
    await deleteButton.click();
    const confirmation = page.getByRole('dialog', {
      name: 'Delete this Constraint?',
    });
    await expect(confirmation).toBeVisible();
    await confirmation.getByRole('button', {
      name: 'Delete Constraint',
      exact: true,
    }).click();
    await expect(confirmation).toBeHidden();
    await expect(constraintRow(page, INTEGER_FIELD)).toHaveCount(0);
  });

  test('MS15-13: Validate greater-than constraints against generated data', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await runConstraintEvaluation(
      page, current.modelId, INTEGER_FIELD, '>', '9', '21',
    );
  });

  test('MS15-14: Validate greater-than-or-equal constraints against generated data', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await runConstraintEvaluation(
      page, current.modelId, INTEGER_FIELD, '>=', '10', '21',
    );
  });

  test('MS15-15: Validate less-than constraints against generated data', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await runConstraintEvaluation(
      page, current.modelId, INTEGER_FIELD, '<', '21', '9',
    );
  });

  test('MS15-16: Validate less-than-or-equal constraints against generated data', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await runConstraintEvaluation(
      page, current.modelId, INTEGER_FIELD, '<=', '20', '9',
    );
  });

  test('MS15-17: Validate equality constraints against generated data', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await runConstraintEvaluation(
      page, current.modelId, 'PRODUCT_TIER', '==', 'Gold', 'Silver',
    );
  });

  test('MS15-18: Validate inequality constraints against generated data', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await runConstraintEvaluation(
      page, current.modelId, 'PRODUCT_TIER', '!=', 'Silver', 'Gold',
    );
  });

  test('MS15-19: Verify constraint result and diagnostics in validation report', async ({ page }, testInfo) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await createConstraintViaApi(
      page, current.modelId, INTEGER_FIELD, '>', '9',
    );
    const jobId = await startGeneration(page, current.modelId, true);
    const report = await runGenerationValidation(page, current.modelId, jobId);
    assertConstraintOutcome(report, 'PASSED', 0);

    const evidence = report.validation?.evidence?.constraints;
    expect(evidence).toBeTruthy();
    expect(evidence!.constraints_checked).toBe(1);
    expect(evidence!.rows_checked).toBe(TARGET_ROWS);
    expect(evidence!.violation_count).toBe(0);
    expect(Object.keys(evidence!.constraints ?? {})).toHaveLength(1);

    await testInfo.attach('ms15-19-constraint-validation-evidence.json', {
      body: JSON.stringify({
        model_id: current.modelId,
        job_id: jobId,
        constraints: evidence,
        rule_results: report.validation?.evidence?.rule_results ?? [],
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS15-20: Reload specification and verify constraint persistence', async ({ page }) => {
    const current = requireScenario();
    await page.goto(`/workspace/${current.modelId}/model-studio`);
    await createConstraintViaApi(
      page, current.modelId, INTEGER_FIELD, '>', UPDATED_VALUE,
    );
    await page.reload();
    await openConstraintsInspector(page);
    let row = constraintRow(page, INTEGER_FIELD);
    await expect(row).toHaveCount(1);
    await expect(row.locator('.constraint-value')).toHaveText(UPDATED_VALUE);

    await page.reload();
    await openConstraintsInspector(page);
    row = constraintRow(page, INTEGER_FIELD);
    await expect(row).toHaveCount(1);
    await expect(row.locator('.constraint-value')).toHaveText(UPDATED_VALUE);
    await expect(row.locator('.constraint-operator')).toHaveText('>');
  });
});
