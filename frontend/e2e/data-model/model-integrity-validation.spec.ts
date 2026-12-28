/**
 * Model Integrity and Validation E2E
 *
 * Purpose:
 * Verify generated field integrity and persisted generation validation
 * evidence through the Model Studio workflow.
 */

import {
  test,
  expect,
  Browser,
  BrowserContext,
  Page,
} from '@playwright/test';
import { randomUUID } from 'node:crypto';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { getE2EEnvironment } from '../support/e2e-environment';

const ENTITY = 'TestRecord';
const TARGET_ROWS = 12;
const MAX_SEMANTIC_VOCABULARY_SIZE = 50;
const EXPECTED_SEMANTIC_VOCABULARY_SIZE = Math.min(
  MAX_SEMANTIC_VOCABULARY_SIZE,
  TARGET_ROWS,
);

const environment = getE2EEnvironment('development');

interface GeneratedPage {
  entity_name: string;
  filename: string;
  columns: string[];
  rows: Record<string, string | null>[];
  total_rows: number;
  offset: number;
  limit: number;
  search: string;
}

interface RuleResult {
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
    valid: boolean;
    entity_count: number;
    expected_rows: number;
    generated_rows: number;
    error_count: number;
    errors: unknown[];
    warnings: unknown[];
    evidence: {
      coverage?: {
        conformance_rules_reported?: number;
        conformance_rules_passed?: number;
        conformance_rules_failed?: number;
        conformance_rules_not_evaluated?: number;
        conformance_status?: string;
      };
      rule_results?: RuleResult[];
    };
  } | null;
}

interface ValidationSummary {
  data_model_id: string;
  job_id: string;
  valid: boolean;
  rows_validated: number;
  expected_rows: number;
  entities_checked: number;
  relationships_checked: number;
  constraints_checked: number;
  error_count: number;
  warning_count: number;
}

interface Scenario {
  modelId: string;
  modelName: string;
  jobId: string;
  generatedData: GeneratedPage;
  report: ValidationReport;
  summary: ValidationSummary;
}

let setupContext: BrowserContext | undefined;
let scenario: Scenario | undefined;
let createdModelName: string | undefined;

function requireScenario(): Scenario {
  if (!scenario) {
    throw new Error(
      'MS25 field integrity scenario was not initialized.',
    );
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

async function getApiAuthorizationHeaders(
  page: Page,
): Promise<Record<string, string>> {
  const storageState = await page.context().storageState();

  const matchingEntries = storageState.origins.flatMap(
    (origin) => origin.localStorage.filter(
      (entry) => entry.name === 'forge.auth.session',
    ),
  );

  expect(
    matchingEntries,
    'Browser context should contain exactly one FORGE authentication session',
  ).toHaveLength(1);

  let session: {
    accessToken?: string;
    tokenType?: string;
  } | null = null;

  try {
    session = JSON.parse(matchingEntries[0].value);
  } catch {
    session = null;
  }

  expect(
    session?.accessToken,
    'Authenticated E2E session should contain an access token',
  ).toBeTruthy();

  expect(session?.tokenType).toBe('Bearer');

  return {
    Authorization: `${session!.tokenType} ${session!.accessToken}`,
  };
}

async function createScenarioModel(
  page: Page,
): Promise<{ modelId: string; modelName: string }> {
  const uniqueId = randomUUID();
  const modelName = `FORGE MS25 Field Integrity ${uniqueId}`;

  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();

  await page.locator('.create-dataModel-card').click();

  const dialog = page.getByRole('dialog', {
    name: 'New Data Model',
  });

  await expect(dialog).toBeVisible();

  await page.locator('#data-model-name').fill(modelName);
  await page.locator('#data-model-description').fill(
    `MS25 field integrity validation scenario ${uniqueId}`,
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
    `${ENTITY},MS25 field integrity test entity,${TARGET_ROWS},FIXED`,
  ].join('\n'));

  await page.getByRole('tab', {
    name: 'Fields & Keys',
    exact: true,
  }).click();

  const fields = [
    [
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
    ].join(','),

    fieldCsv('RECORD_ID', 'IDENTIFIER', {
      identity_position: '1',
      identity_strategy: 'SEQUENTIAL_ID',
    }),

    fieldCsv('INTEGER_UNIFORM', 'INTEGER', {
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

    fieldCsv('UNIQUE_DESCRIPTION', 'STRING', {
      generation_strategy: 'RANDOM',
      generator: 'SEMANTIC',
      semantic_description:
        'A distinct engineering component description for an aerospace manufacturing record',
      semantic_mode: 'UNIQUE',
    }),

    fieldCsv('PRODUCT_CATEGORY', 'STRING', {
      generation_strategy: 'RANDOM',
      generator: 'SEMANTIC',
      semantic_description:
        'A category of aerospace manufacturing components or systems',
      semantic_mode: 'VOCABULARY',
    }),

    fieldCsv('IS_ACTIVE', 'BOOLEAN', {
      generation_strategy: 'RANDOM',
    }),

    fieldCsv('PRODUCT_TIER', 'CATEGORICAL', {
      generation_strategy: 'RANDOM',
      distribution: 'CATEGORICAL',
      values: '["Bronze","Silver","Gold"]',
    }),
  ];

  await page.locator('#csv-section-input').fill(fields.join('\n'));

  await page.getByRole('tab', {
    name: 'Foreign Keys',
    exact: true,
  }).click();

  await page.locator('#csv-section-input').fill(
    'source_entity,source_fields,target_entity',
  );

  await page.getByRole('tab', {
    name: 'Relationships',
    exact: true,
  }).click();

  await page.locator('#csv-section-input').fill(
    'source_entity,target_entity,type,source_participation,target_participation',
  );

  await page.getByRole('tab', {
    name: 'Constraints',
    exact: true,
  }).click();

  await page.locator('#csv-section-input').fill(
    'entity,field,operator,value',
  );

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

  await expect(confirmButton).toBeEnabled({
    timeout: 60_000,
  });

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

async function getGeneratedArtifact(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<GeneratedPage> {
  const origin = new URL(page.url()).origin;

  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}/artifacts/${ENTITY}/data?offset=0&limit=200`,
    {
      headers: await getApiAuthorizationHeaders(page),
    },
  );

  expect(
    response.status(),
    `Generated artifact request failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as GeneratedPage;
}

async function runGenerationValidation(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<{
  report: ValidationReport;
  summary: ValidationSummary;
}> {
  const origin = new URL(page.url()).origin;
  const headers = await getApiAuthorizationHeaders(page);

  const endpoint =
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}/validation`;

  const startResponse = await page.context().request.post(
    endpoint,
    {
      headers,
      data: {},
    },
  );

  expect(
    startResponse.ok(),
    `Could not start generation validation: ${await startResponse.text()}`,
  ).toBe(true);

  let terminalStatus = '';

  await expect.poll(
    async () => {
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
    },
    {
      message: `Validation analysis did not reach a terminal state for job ${jobId}`,
      timeout: 240_000,
      intervals: [1_000, 2_000, 5_000],
    },
  ).toMatch(/^(COMPLETED|FAILED)$/);

  expect(
    terminalStatus,
    `Generation validation failed for job ${jobId}`,
  ).toBe('COMPLETED');

  const reportResponse = await page.context().request.get(
    endpoint,
    { headers },
  );

  expect(
    reportResponse.status(),
    `Validation report request failed: ${await reportResponse.text()}`,
  ).toBe(200);

  const report = await reportResponse.json() as ValidationReport;

  expect(report.data_model_id).toBe(modelId);
  expect(report.job_id).toBe(jobId);
  expect(
    report.validation,
    'Completed validation should have a persisted report',
  ).not.toBeNull();

  const summaryResponse = await page.context().request.get(
    `${endpoint}/summary`,
    { headers },
  );

  expect(
    summaryResponse.status(),
    `Validation summary request failed: ${await summaryResponse.text()}`,
  ).toBe(200);

  const summary = await summaryResponse.json() as ValidationSummary;

  expect(summary.data_model_id).toBe(modelId);
  expect(summary.job_id).toBe(jobId);

  return { report, summary };
}

async function prepareScenario(browser: Browser): Promise<void> {
  setupContext = await browser.newContext({
    baseURL: environment.frontendBaseURL,
    storageState: environment.authStatePath,
  });

  const page = await setupContext.newPage();

  const model = await createScenarioModel(page);
  createdModelName = model.modelName;

  await importSpecification(page, model.modelId);

  await page.getByRole('button', {
    name: 'Continue to Validation',
    exact: true,
  }).click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${model.modelId}/model-validation$`),
  );

  await expect(
    page.getByText('Ready for Population', {
      exact: true,
    }),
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

  await page.getByRole('button', {
    name: 'Start Generation',
    exact: true,
  }).click();

  await expect(
    page.getByText('Generation completed', {
      exact: true,
    }),
  ).toBeVisible({ timeout: 240_000 });

  await page.getByRole('button', {
    name: 'Continue to Results',
    exact: true,
  }).click();

  await expect(page).toHaveURL(
    new RegExp(
      `/workspace/${model.modelId}/data-model/results/[^/]+$`,
    ),
    { timeout: 60_000 },
  );

  const resultsPath = new URL(page.url()).pathname;
  const jobMatch = resultsPath.match(
    /\/data-model\/results\/([^/]+)/,
  );

  expect(jobMatch, 'Expected generation job ID in Results URL').not.toBeNull();

  const generatedData = await getGeneratedArtifact(
    page,
    model.modelId,
    jobMatch![1],
  );

  expect(generatedData.entity_name).toBe(ENTITY);
  expect(generatedData.total_rows).toBe(TARGET_ROWS);
  expect(generatedData.rows).toHaveLength(TARGET_ROWS);

  const { report, summary } = await runGenerationValidation(
    page,
    model.modelId,
    jobMatch![1],
  );

  scenario = {
    ...model,
    jobId: jobMatch![1],
    generatedData,
    report,
    summary,
  };

  await page.close();
}

async function deleteScenarioModel(): Promise<void> {
  if (!setupContext || !createdModelName) {
    return;
  }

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

    if (count === 0) {
      return;
    }

    expect(
      count,
      'Cleanup must identify exactly one MS25-owned model before deletion',
    ).toBe(1);

    const actionsButton = card.getByRole('button', {
      name: 'Data Model actions',
    });

    await actionsButton.click({ timeout: 8_000 });

    await expect(actionsButton).toHaveAttribute(
      'aria-expanded',
      'true',
      { timeout: 5_000 },
    );

    const menu = card.getByRole('menu');
    await expect(menu).toBeVisible({ timeout: 5_000 });

    await menu.getByRole('menuitem', {
      name: /Edit/,
    }).click({ timeout: 8_000 });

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

    const confirmButton = confirmation.locator(
      'button.confirm-button',
    );

    await expect(confirmButton).toBeEnabled();
    await confirmButton.click();

    await expect(card).toHaveCount(0, {
      timeout: 30_000,
    });
  } finally {
    await page.close();
  }
}

test.describe('MS25 - Model integrity and validation', () => {
  test.describe.configure({ timeout: 600_000 });

  test.beforeAll(async ({ browser }) => {
    await prepareScenario(browser);
  });

  test.afterAll(async () => {
    try {
      await deleteScenarioModel();
    } finally {
      await setupContext?.close();
      setupContext = undefined;
    }
  });

  test('MS25-01: Field schema conforms to specification', async () => {
    const data = requireScenario().generatedData;

    expect(data.entity_name).toBe(ENTITY);
    expect(data.columns).toEqual(expect.arrayContaining([
      'RECORD_ID',
      'INTEGER_UNIFORM',
      'DECIMAL_UNIFORM',
      'UNIQUE_DESCRIPTION',
      'PRODUCT_CATEGORY',
      'IS_ACTIVE',
      'PRODUCT_TIER',
    ]));

    for (const row of data.rows) {
      for (const field of data.columns) {
        expect(
          row[field],
          `Generated field ${field} should be present`,
        ).not.toBeNull();
      }
    }
  });

  test('MS25-02: Generated field types conform to declarations', async () => {
    const rows = requireScenario().generatedData.rows;

    for (const row of rows) {
      expect(Number.isInteger(Number(row.INTEGER_UNIFORM))).toBe(true);
      expect(Number.isFinite(Number(row.DECIMAL_UNIFORM))).toBe(true);

      expect(
        ['true', 'false'],
        'IS_ACTIVE should contain boolean values',
      ).toContain(String(row.IS_ACTIVE).toLowerCase());

      expect(String(row.UNIQUE_DESCRIPTION).trim().length).toBeGreaterThan(0);
      expect(String(row.PRODUCT_CATEGORY).trim().length).toBeGreaterThan(0);
    }
  });

  test('MS25-03: Field values conform to configured domains', async () => {
    const rows = requireScenario().generatedData.rows;

    for (const row of rows) {
      const integerValue = Number(row.INTEGER_UNIFORM);
      const decimalValue = Number(row.DECIMAL_UNIFORM);

      expect(integerValue).toBeGreaterThanOrEqual(10);
      expect(integerValue).toBeLessThanOrEqual(20);

      expect(decimalValue).toBeGreaterThanOrEqual(1);
      expect(decimalValue).toBeLessThanOrEqual(9.99);

      expect(
        ['Bronze', 'Silver', 'Gold'],
        'PRODUCT_TIER should belong to its configured categorical domain',
      ).toContain(row.PRODUCT_TIER);
    }
  });

  test('MS25-04: Identity values are present and unique', async () => {
    const rows = requireScenario().generatedData.rows;
    const identities = rows.map((row) => row.RECORD_ID);

    expect(
      identities.every((value) => Boolean(value?.trim())),
      'Identity values must not be missing',
    ).toBe(true);

    expect(
      new Set(identities).size,
      'Identity values must be unique',
    ).toBe(rows.length);
  });

  test('MS25-05: Semantic UNIQUE values are distinct', async () => {
    const rows = requireScenario().generatedData.rows;
    const descriptions = rows.map(
      (row) => row.UNIQUE_DESCRIPTION?.trim(),
    );

    expect(
      descriptions.every((value) => Boolean(value)),
      'Semantic UNIQUE values must not be empty',
    ).toBe(true);

    expect(
      new Set(descriptions).size,
      'Semantic UNIQUE values must be distinct',
    ).toBe(TARGET_ROWS);
  });

  test('MS25-06: Population completeness matches expected rows', async () => {
    const data = requireScenario().generatedData;

    expect(data.rows).toHaveLength(TARGET_ROWS);
    expect(data.total_rows).toBe(TARGET_ROWS);
  });

  test('MS25-07: SEMANTIC VOCABULARY values belong to persisted vocabulary', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();

    const values = current.generatedData.rows.map(
      (row) => row.PRODUCT_CATEGORY ?? '',
    );

    expect(values).toHaveLength(TARGET_ROWS);
    expect(
      values.every((value) => value.trim().length > 0),
      'Generated vocabulary values must not be empty',
    ).toBe(true);

    const semanticDataModelRoot =
      process.env.FORGE_E2E_DATA_MODEL_ROOT ??
      path.resolve(__dirname, '../../../backend/api/data/data_model');

    const semanticPath = path.resolve(
      semanticDataModelRoot,
      current.modelId,
      'generation',
      current.jobId,
      'semantic.json',
    );

    const semanticDocument = JSON.parse(
      readFileSync(semanticPath, 'utf8'),
    ) as {
      job_id?: string;
      fields?: Record<string, {
        mode?: string;
        values?: string[];
      }>;
    };

    expect(semanticDocument.job_id).toBe(current.jobId);

    const vocabularyRecord =
      semanticDocument.fields?.[`${ENTITY}.PRODUCT_CATEGORY`];

    expect(vocabularyRecord).toBeTruthy();

    if (!vocabularyRecord) {
      throw new Error(
        `Persisted semantic vocabulary is missing for ${ENTITY}.PRODUCT_CATEGORY.`,
      );
    }

    expect(vocabularyRecord.mode).toBe('VOCABULARY');
    expect(vocabularyRecord.values).toHaveLength(
      EXPECTED_SEMANTIC_VOCABULARY_SIZE,
    );

    const vocabularyValues = vocabularyRecord.values!;

    expect(
      vocabularyValues.every(
        (value) => typeof value === 'string' && value.trim().length > 0,
      ),
      'Persisted vocabulary must contain non-empty strings',
    ).toBe(true);

    const vocabulary = new Set(vocabularyValues);
    const outOfVocabulary = [...new Set(values)].filter(
      (value) => !vocabulary.has(value),
    );

    expect(
      outOfVocabulary,
      'Every generated PRODUCT_CATEGORY value must belong to the persisted vocabulary.',
    ).toEqual([]);

    await testInfo.attach('ms25-vocabulary-verification.json', {
      body: JSON.stringify({
        model_id: current.modelId,
        job_id: current.jobId,
        field: `${ENTITY}.PRODUCT_CATEGORY`,
        mode: vocabularyRecord.mode,
        expected_vocabulary_size: EXPECTED_SEMANTIC_VOCABULARY_SIZE,
        vocabulary_size: vocabularyValues.length,
        generated_rows: values.length,
        generated_distinct_values: new Set(values).size,
        out_of_vocabulary_values: outOfVocabulary,
        semantic_artifact: semanticPath,
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS25-08: Detailed validation report and conformance results are consistent', async () => {
    const current = requireScenario();
    const validation = current.report.validation;

    expect(validation).not.toBeNull();

    expect(current.report.data_model_id).toBe(current.modelId);
    expect(current.report.job_id).toBe(current.jobId);

    expect(validation!.valid).toBe(true);
    expect(validation!.entity_count).toBe(1);
    expect(validation!.expected_rows).toBe(TARGET_ROWS);
    expect(validation!.generated_rows).toBe(TARGET_ROWS);
    expect(validation!.error_count).toBe(0);
    expect(validation!.errors).toHaveLength(0);

    const evidence = validation!.evidence;
    const coverage = evidence.coverage;
    const rules = evidence.rule_results ?? [];

    expect(coverage).toBeTruthy();
    expect(rules.length).toBeGreaterThan(0);

    const requiredCategories = [
      'SCHEMA',
      'IDENTITY',
      'DOMAIN',
      'SEMANTIC_UNIQUENESS',
      'POPULATION',
    ];

    for (const category of requiredCategories) {
      const categoryRules = rules.filter(
        (rule) => rule.category === category,
      );

      expect(
        categoryRules.length,
        `Expected ${category} conformance evidence`,
      ).toBeGreaterThan(0);

      expect(
        categoryRules.every(
          (rule) => rule.status === 'PASSED' && rule.evaluated !== false,
        ),
        `${category} rules should all pass for this valid dataset`,
      ).toBe(true);
    }

    expect(coverage!.conformance_status).toBe('CONFORMANT');
    expect(coverage!.conformance_rules_reported).toBe(rules.length);
    expect(coverage!.conformance_rules_failed).toBe(0);
    expect(coverage!.conformance_rules_not_evaluated).toBe(0);
    expect(coverage!.conformance_rules_passed).toBe(rules.length);

  });

  test('MS25-09: Compact validation summary is consistent', async () => {
    const current = requireScenario();
    const validation = current.report.validation;
    const summary = current.summary;

    expect(validation).not.toBeNull();

    expect(summary.data_model_id).toBe(current.modelId);
    expect(summary.job_id).toBe(current.jobId);
    expect(summary.valid).toBe(validation!.valid);
    expect(summary.expected_rows).toBe(validation!.expected_rows);
    expect(summary.rows_validated).toBe(validation!.generated_rows);
    expect(summary.entities_checked).toBe(validation!.entity_count);
    expect(summary.relationships_checked).toBe(0);
    expect(summary.constraints_checked).toBe(0);
    expect(summary.error_count).toBe(validation!.error_count);
    expect(summary.warning_count).toBe(validation!.warnings.length);
  });
});
