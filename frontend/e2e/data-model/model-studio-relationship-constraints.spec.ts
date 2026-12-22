/**
 * Model Studio Relationship Constraints E2E
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Verify relationship constraint workflows in the FORGE Model Studio through end-to-end browser tests.
 *
 * Responsibilities:
 * -----------------
 * - Exercise relationship setup and configuration through the application UI.
 * - Verify generation execution and generated relationship data.
 * - Validate persisted specifications and generation validation results.
 */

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

const PARENT_ENTITY = 'Parent';
const CHILD_ENTITY = 'Child';
const PARENT_FIELD = 'PARENT_ID';
const CHILD_ID_FIELD = 'CHILD_ID';
const CHILD_FK_FIELD = 'PARENT_ID';
const TARGET_ROWS = 12;

const environment = getE2EEnvironment('development');

interface Scenario {
  modelId: string;
  modelName: string;
}

interface RelationshipSpecificationOptions {
  childFirst?: boolean;
  parentPopulationCount?: number;
  childPopulationCount?: number;
  parentPopulationScaling?: 'FIXED' | 'SCALABLE';
  childPopulationScaling?: 'FIXED' | 'SCALABLE';
  sourceParticipation?: 'OPTIONAL' | 'MANDATORY';
}

interface GenerationJob {
  data_model_id: string;
  job_id: string;
  status: string;
  total_target_rows: number;
  total_generated_rows: number;
  progress: number;
  validation?: {
    evidence?: {
      rule_results?: RelationshipRuleResult[];
    };
  } | null;
}

interface GenerationValidationReport {
  data_model_id: string;
  job_id: string;
  validation: {
    evidence?: {
      rule_results?: RelationshipRuleResult[];
    };
  } | null;
}

interface RelationshipRuleResult {
  rule_id: string;
  category: string;
  status: string;
  evaluated?: boolean;
  details?: Record<string, unknown>;
}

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

let setupContext: BrowserContext | undefined;
let scenario: Scenario | undefined;
let createdModelName: string | undefined;

function requireScenario(): Scenario {
  if (!scenario) {
    throw new Error(
      'MS14 relationship scenario was not initialized.',
    );
  }

  return scenario;
}

function generationUrl(modelId: string): string {
  return `/workspace/${modelId}/data-model/generate`;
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

async function getGenerationJob(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<GenerationJob> {
  const origin = new URL(page.url()).origin;

  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}`,
    {
      headers: await getApiAuthorizationHeaders(page),
    },
  );

  expect(
    response.status(),
    `Generation job request failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as GenerationJob;
}

async function runGenerationValidation(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<GenerationValidationReport> {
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

  let terminalStatus = "";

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
  ).toBe("COMPLETED");

  const reportResponse = await page.context().request.get(
    endpoint,
    { headers },
  );

  expect(
    reportResponse.status(),
    `Validation report request failed: ${await reportResponse.text()}`,
  ).toBe(200);

  const report = await reportResponse.json() as GenerationValidationReport;

  expect(report.data_model_id).toBe(modelId);
  expect(report.job_id).toBe(jobId);
  expect(
    report.validation,
    "Completed validation should have a persisted report",
  ).not.toBeNull();

  return report;
}

async function getCanonicalSpecification(
  page: Page,
  modelId: string,
): Promise<Record<string, unknown>> {
  const origin = new URL(page.url()).origin;

  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/specification`,
    {
      headers: await getApiAuthorizationHeaders(page),
    },
  );

  expect(
    response.status(),
    `Canonical specification request failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as Record<string, unknown>;
}

async function getGeneratedArtifact(
  page: Page,
  modelId: string,
  jobId: string,
  entityName: string,
): Promise<GeneratedPage> {
  const origin = new URL(page.url()).origin;
  const query = new URLSearchParams({
    offset: '0',
    limit: '200',
  });

  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/generation/` +
      `${jobId}/artifacts/${encodeURIComponent(entityName)}/data?${query}`,
    {
      headers: await getApiAuthorizationHeaders(page),
    },
  );

  expect(
    response.status(),
    `${entityName} artifact request failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as GeneratedPage;
}

async function createScenarioModel(
  page: Page,
): Promise<Scenario> {
  const uniqueId =
    `${Date.now()}-${randomUUID().slice(0, 8)}`;

  const modelName = `FORGE MS14 E2E ${uniqueId}`;

  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();

  await page.locator('.create-dataModel-card').click();

  const dialog = page.getByRole('dialog', {
    name: 'New Data Model',
  });

  await expect(dialog).toBeVisible();

  await page.locator('#data-model-name').fill(modelName);
  await page.locator('#data-model-description').fill(
    `MS14 relationship constraint regression scenario ${uniqueId}`,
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

  expect(
    match,
    'Expected model ID in Model Studio URL',
  ).not.toBeNull();

  return {
    modelId: match![1],
    modelName,
  };
}

async function importRelationshipSpecification(
  page: Page,
  modelId: string,
  childForeignKeyType: string = 'IDENTIFIER',
  expectReplacementToBeBlocked: boolean = false,
  options: RelationshipSpecificationOptions = {},
): Promise<void> {
  await page.getByRole('button', {
    name: /CSV Specification/,
  }).click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/specification-wizard$`),
  );

  // Entities
  await page.getByRole('tab', {
    name: 'Entities',
    exact: true,
  }).click();

  const parentEntityRow =
    `${PARENT_ENTITY},MS14 parent entity,` +
    `${options.parentPopulationCount ?? TARGET_ROWS},` +
    `${options.parentPopulationScaling ?? 'FIXED'}`;

  const childEntityRow =
    `${CHILD_ENTITY},MS14 child entity,` +
    `${options.childPopulationCount ?? TARGET_ROWS},` +
    `${options.childPopulationScaling ?? 'FIXED'}`;

  const entityRows = options.childFirst
    ? [childEntityRow, parentEntityRow]
    : [parentEntityRow, childEntityRow];

  await page.locator('#csv-section-input').fill([
    'entity,description,population_count,population_scaling',
    ...entityRows,
  ].join('\n'));

  // Fields and keys
  await page.getByRole('tab', {
    name: 'Fields & Keys',
    exact: true,
  }).click();

  const fieldHeader = [
    'entity',
    'field',
    'type',
    'identity_position',
    'identity_strategy',
    'identity_start',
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
  ].join(',');

  const fields = [
    [
      PARENT_ENTITY,
      PARENT_FIELD,
      'IDENTIFIER',
      '1',
      'SEQUENTIAL_ID',
      '1',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
    ].join(','),
    [
      CHILD_ENTITY,
      CHILD_ID_FIELD,
      'IDENTIFIER',
      '1',
      'SEQUENTIAL_ID',
      '1',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
    ].join(','),
    [
      CHILD_ENTITY,
      CHILD_FK_FIELD,
      childForeignKeyType,
      '',
      childForeignKeyType === 'IDENTIFIER' ? 'SEQUENTIAL_ID' : '',
      childForeignKeyType === 'IDENTIFIER' ? '1' : '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
      '',
    ].join(','),
  ];

  await page.locator('#csv-section-input').fill([
    fieldHeader,
    ...fields,
  ].join('\n'));

  // Foreign key: Child.PARENT_ID -> Parent.PARENT_ID
  await page.getByRole('tab', {
    name: 'Foreign Keys',
    exact: true,
  }).click();

  await page.locator('#csv-section-input').fill([
    'source_entity,source_fields,target_entity',
    `${CHILD_ENTITY},"[""${CHILD_FK_FIELD}""]",${PARENT_ENTITY}`,
  ].join('\n'));

  // Parent -> Child, one-to-many.
  // Child participation is mandatory. Parent participation is optional.
  await page.getByRole('tab', {
    name: 'Relationships',
    exact: true,
  }).click();

  await page.locator('#csv-section-input').fill([
    'source_entity,target_entity,type,source_participation,target_participation',
    `${PARENT_ENTITY},${CHILD_ENTITY},ONE_TO_MANY,${options.sourceParticipation ?? 'OPTIONAL'},MANDATORY`,
  ].join('\n'));

  // No additional business constraints in this scenario.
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

  if (expectReplacementToBeBlocked) {
    const incompatibleFinding = page.locator('.finding-row').filter({
      hasText: 'Incompatible foreign key field types',
    });

    await expect(incompatibleFinding).toBeVisible({
      timeout: 60_000,
    });

    await expect(
      page.getByText('Requires Attention', { exact: true }),
    ).toBeVisible();

    await expect(confirmButton).toBeDisabled();

    return;
  }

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

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/model-validation$`),
  );

  await page.goto(`/workspace/${modelId}/model-studio`);

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/model-studio$`),
    { timeout: 60_000 },
  );
}

async function prepareScenario(
  browser: Browser,
  mandatorySourceParticipationScenario: boolean = false,
  optionalParentCoverageScenario: boolean = false,
): Promise<void> {
  setupContext = await browser.newContext({
    baseURL: environment.frontendBaseURL,
    storageState: environment.authStatePath,
  });

  const page = await setupContext.newPage();

  const model = await createScenarioModel(page);
  createdModelName = model.modelName;

  await importRelationshipSpecification(
    page,
    model.modelId,
    'IDENTIFIER',
    false,
    mandatorySourceParticipationScenario
      ? {
          childFirst: true,
          parentPopulationCount: TARGET_ROWS,
          parentPopulationScaling: 'FIXED',
          childPopulationCount: TARGET_ROWS,
          childPopulationScaling: 'SCALABLE',
          sourceParticipation: 'MANDATORY',
        }
      : optionalParentCoverageScenario
        ? {
            parentPopulationCount: TARGET_ROWS * 2,
            parentPopulationScaling: 'FIXED',
            childPopulationCount: TARGET_ROWS,
            childPopulationScaling: 'FIXED',
          }
        : {},
  );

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

  if (!mandatorySourceParticipationScenario) {
    await page.getByRole('button', {
      name: 'Review & Accept Plan',
      exact: true,
    }).click();

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${model.modelId}/data-model/generate$`),
      { timeout: 60_000 },
    );
  }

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
      'Cleanup must identify exactly one MS14-owned model before deletion',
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

test.describe('MS14 - Relationship constraints', () => {
  test.describe.configure({ timeout: 600_000 });

  test.beforeEach(async ({ browser }, testInfo) => {
    scenario = undefined;
    createdModelName = undefined;
    setupContext = undefined;

    const mandatorySourceParticipationScenario =
      testInfo.title.includes('MS14-06');
    const optionalParentCoverageScenario =
      testInfo.title.includes('MS14-08');

    await prepareScenario(
      browser,
      mandatorySourceParticipationScenario,
      optionalParentCoverageScenario,
    );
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

  test('MS14-02: Reject relationship with incompatible FK field types', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();

    // The saved model has a valid IDENTIFIER-to-IDENTIFIER foreign key.
    // Submit a replacement candidate with Child.PARENT_ID changed to STRING.
    await page.goto(
      `/workspace/${current.modelId}/model-studio`,
    );

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${current.modelId}/model-studio$`),
    );

    const savedSpecificationBefore =
      await getCanonicalSpecification(page, current.modelId);

    await importRelationshipSpecification(
      page,
      current.modelId,
      'STRING',
      true,
    );

    const savedSpecificationAfter =
      await getCanonicalSpecification(page, current.modelId);

    expect(
      savedSpecificationAfter,
      'Rejected replacement must not modify the canonical saved specification',
    ).toEqual(savedSpecificationBefore);

    await attachEvidence(
      testInfo,
      'ms14-02-incompatible-foreign-key-evidence.json',
      {
        model_id: current.modelId,
        attempted_relationship: {
          source_entity: CHILD_ENTITY,
          source_field: CHILD_FK_FIELD,
          source_field_type: 'STRING',
          target_entity: PARENT_ENTITY,
          target_field: PARENT_FIELD,
          target_field_type: 'IDENTIFIER',
        },
        expected_finding: 'Incompatible foreign key field types',
        validation_status: 'Requires Attention',
        replacement_confirmation_enabled: false,
        persisted_specification_unchanged: true,
      },
    );
  });

  test('MS14-03: Edit source participation and enforce the updated rule during generation', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();

    await page.goto(`/workspace/${current.modelId}/model-studio`);

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${current.modelId}/model-studio$`),
    );

    // Open the Parent entity and its relationship inspector.
    const parentNode = page
      .locator('app-model-studio-entity-node')
      .filter({ hasText: PARENT_ENTITY });

    await expect(parentNode).toHaveCount(1);
    await parentNode.click();

    const inspector = page.locator('app-model-studio-entity-inspector');

    await inspector.getByRole('button', {
      name: 'Foreign Keys',
      exact: true,
    }).click();

    await inspector.getByRole('button', {
      name: /Relationships/,
    }).click();

    const relationshipInspector = inspector.locator(
      'app-inspector-relationships',
    );

    await expect(relationshipInspector).toBeVisible();

    const relationshipRow = relationshipInspector.locator(
      'app-inspector-row',
    );

    await expect(relationshipRow).toHaveCount(1);

    // Edit the existing Parent -> Child relationship.
    await relationshipRow.locator(
      'button.inspector-row-edit',
    ).click();

    const dialog = page.getByRole('dialog', {
      name: 'Edit Relationship',
      exact: true,
    });

    await expect(dialog).toBeVisible();

    const participationCards = dialog.locator('.participation-card');
    await expect(participationCards).toHaveCount(2);

    // Change only source participation from OPTIONAL to MANDATORY.
    await participationCards.nth(0).getByRole('button', {
      name: 'Every record',
      exact: true,
    }).click();

    await expect(
      participationCards.nth(0).getByRole('button', {
        name: 'Every record',
        exact: true,
      }),
    ).toHaveClass(/active/);

    await expect(
      participationCards.nth(1).getByRole('button', {
        name: 'Every record',
        exact: true,
      }),
    ).toHaveClass(/active/);

    await dialog.locator('button.save-button').click();

    await expect(dialog).toBeHidden();

    await expect(
      page.getByText('Relationship updated'),
    ).toBeVisible({ timeout: 30_000 });

    // Verify the canonical persisted specification.
    const savedSpecification = await getCanonicalSpecification(
      page,
      current.modelId,
    );

    const savedSpecificationJson = JSON.stringify(savedSpecification);

    expect(
      savedSpecificationJson,
      'Saved specification must contain mandatory source participation',
    ).toContain('"source_participation":"MANDATORY"');

    expect(
      savedSpecificationJson,
      'Target participation must remain mandatory',
    ).toContain('"target_participation":"MANDATORY"');

    // Reload and verify the relationship remains updated in Model Studio.
    await page.reload();

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${current.modelId}/model-studio$`),
    );

    const reloadedParentNode = page
      .locator('app-model-studio-entity-node')
      .filter({ hasText: PARENT_ENTITY });

    await expect(reloadedParentNode).toHaveCount(1);
    await reloadedParentNode.click();

    const reloadedInspector = page.locator(
      'app-model-studio-entity-inspector',
    );

    await reloadedInspector.getByRole('button', {
      name: 'Foreign Keys',
      exact: true,
    }).click();

    await reloadedInspector.getByRole('button', {
      name: /Relationships/,
    }).click();

    const reloadedRelationship = reloadedInspector.locator(
      'app-inspector-relationships app-inspector-row',
    );

    await expect(reloadedRelationship).toHaveCount(1);

    await expect(
      reloadedRelationship.locator('.source-participation'),
    ).toHaveAttribute('aria-label', 'Source participation: MANDATORY');

    await expect(
      reloadedRelationship.locator('.target-participation'),
    ).toHaveAttribute('aria-label', 'Target participation: MANDATORY');

    // Generate using the edited canonical specification.
    await page.goto(generationUrl(current.modelId));

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${current.modelId}/data-model/generate$`),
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

    await expect(page).toHaveURL(
      new RegExp(
        `/workspace/${current.modelId}/data-model/generate/[^/]+$`,
      ),
      { timeout: 60_000 },
    );

    const match = page.url().match(
      /\/data-model\/generate\/([^/]+)$/,
    );

    expect(match, 'Expected job ID in generation URL').not.toBeNull();

    const jobId = match![1];

    const job = await getGenerationJob(
      page,
      current.modelId,
      jobId,
    );

    expect(job.status).toBe('COMPLETED');
    expect(job.total_target_rows).toBe(TARGET_ROWS * 2);
    expect(job.total_generated_rows).toBe(TARGET_ROWS * 2);

    const validation = await runGenerationValidation(
      page,
      current.modelId,
      jobId,
    );
    const ruleResults = validation.validation?.evidence?.rule_results ?? [];

    const relationshipRules = ruleResults.filter(
      (rule) => rule.category === 'RELATIONSHIP_CARDINALITY',
    );

    expect(
      relationshipRules.length,
      'Expected relationship cardinality validation evidence',
    ).toBeGreaterThan(0);

    expect(
      relationshipRules.every(
        (rule) => rule.status === 'PASSED' && rule.evaluated !== false,
      ),
      'Updated relationship cardinality rules must pass',
    ).toBe(true);

    const parentData = await getGeneratedArtifact(
      page,
      current.modelId,
      jobId,
      PARENT_ENTITY,
    );

    const childData = await getGeneratedArtifact(
      page,
      current.modelId,
      jobId,
      CHILD_ENTITY,
    );

    expect(parentData.rows).toHaveLength(TARGET_ROWS);
    expect(childData.rows).toHaveLength(TARGET_ROWS);

    const parentKeys = new Set(
      parentData.rows.map((row) => row[PARENT_FIELD]),
    );

    const childReferences = childData.rows.map(
      (row) => row[CHILD_FK_FIELD],
    );

    const referencedParentKeys = new Set(
      childReferences.filter(
        (reference): reference is string =>
          reference !== null &&
          reference !== undefined &&
          reference !== '',
      ),
    );

    expect(
      referencedParentKeys,
      'Every generated Parent must have at least one associated Child',
    ).toEqual(parentKeys);

    const unreferencedParents = [...parentKeys].filter(
      (parentKey) => !referencedParentKeys.has(parentKey),
    );

    expect(
      unreferencedParents,
      'Mandatory source participation must not leave any Parent unreferenced',
    ).toEqual([]);

    await attachEvidence(
      testInfo,
      'ms14-03-edited-source-participation-evidence.json',
      {
        model_id: current.modelId,
        job_id: jobId,
        relationship: {
          source_entity: PARENT_ENTITY,
          target_entity: CHILD_ENTITY,
          type: 'ONE_TO_MANY',
          source_participation: 'MANDATORY',
          target_participation: 'MANDATORY',
        },
        persisted_after_reload: true,
        generation_status: job.status,
        parent_count: parentData.total_rows,
        child_count: childData.total_rows,
        distinct_referenced_parent_count: referencedParentKeys.size,
        unreferenced_parent_count: unreferencedParents.length,
        relationship_rules: relationshipRules,
      },
    );
  });

  test('MS14-04: Delete relationship and release dependent foreign key', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();

    await page.goto(`/workspace/${current.modelId}/model-studio`);

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${current.modelId}/model-studio$`),
    );

    // Open Parent and its relationship inspector.
    const parentNode = page
      .locator('app-model-studio-entity-node')
      .filter({ hasText: PARENT_ENTITY });

    await expect(parentNode).toHaveCount(1);
    await parentNode.click();

    const parentInspector = page.locator(
      'app-model-studio-entity-inspector',
    );

    await parentInspector.getByRole('button', {
      name: 'Foreign Keys',
      exact: true,
    }).click();

    await parentInspector.getByRole('button', {
      name: /Relationships/,
    }).click();

    const relationshipInspector = parentInspector.locator(
      'app-inspector-relationships',
    );

    const relationshipRow = relationshipInspector.locator(
      'app-inspector-row',
    );

    await expect(relationshipRow).toHaveCount(1);

    // Delete the relationship using the actual Model Studio workflow.
    await relationshipRow.locator(
      'button.inspector-row-edit',
    ).click();

    const relationshipDialog = page.getByRole('dialog', {
      name: 'Edit Relationship',
      exact: true,
    });

    await expect(relationshipDialog).toBeVisible();

    await relationshipDialog.locator(
      'button.delete-relationship-button',
    ).click();

    const relationshipConfirmation = page.getByRole('dialog', {
      name: 'Delete this Relationship?',
      exact: true,
    });

    await expect(relationshipConfirmation).toBeVisible();

    await relationshipConfirmation.locator(
      'button.confirm-button',
    ).click();

    await expect(relationshipConfirmation).toBeHidden();
    await expect(relationshipDialog).toBeHidden();

    await expect(
      page.getByText('Relationship deleted'),
    ).toBeVisible({ timeout: 30_000 });

    await expect(relationshipRow).toHaveCount(0);

    // The relationship must be gone, but its dependent FK must remain.
    const afterRelationshipDeletion =
      await getCanonicalSpecification(page, current.modelId);

    const relationshipsAfterDeletion =
      afterRelationshipDeletion['relationships'] as unknown[];

    const foreignKeysAfterRelationshipDeletion =
      afterRelationshipDeletion['foreign_keys'] as unknown[];

    expect(
      relationshipsAfterDeletion,
      'Deleted relationship must be absent from the canonical specification',
    ).toHaveLength(0);

    expect(
      foreignKeysAfterRelationshipDeletion,
      'Deleting a relationship must preserve its independently managed foreign key',
    ).toHaveLength(1);

    expect(
      JSON.stringify(foreignKeysAfterRelationshipDeletion),
      'The retained foreign key must still map Child.PARENT_ID',
    ).toContain(CHILD_FK_FIELD);

    // Select Child, where the dependent foreign key is defined.
    const childNode = page
      .locator('app-model-studio-entity-node')
      .filter({ hasText: CHILD_ENTITY });

    await expect(childNode).toHaveCount(1);
    await childNode.click();

    const childInspector = page.locator(
      'app-model-studio-entity-inspector',
    );

    await childInspector.getByRole('button', {
      name: 'Foreign Keys',
      exact: true,
    }).click();

    const foreignKeyInspector = childInspector.locator(
      'app-inspector-foreign-keys',
    );

    const foreignKeyRow = foreignKeyInspector.locator(
      'app-inspector-row',
    );

    await expect(foreignKeyRow).toHaveCount(1);

    // The FK can now be deleted because its relationship dependency is gone.
    await foreignKeyRow.locator(
      'button.inspector-row-edit',
    ).click();

    const foreignKeyDialog = page.getByRole('dialog', {
      name: 'Edit Foreign Key',
      exact: true,
    });

    await expect(foreignKeyDialog).toBeVisible();

    await foreignKeyDialog.locator(
      'button.delete-foreign-key-button',
    ).click();

    const foreignKeyConfirmation = page.getByRole('dialog', {
      name: 'Delete this Foreign Key?',
      exact: true,
    });

    await expect(foreignKeyConfirmation).toBeVisible();

    await foreignKeyConfirmation.locator(
      'button.confirm-button',
    ).click();

    await expect(foreignKeyConfirmation).toBeHidden();
    await expect(foreignKeyDialog).toBeHidden();

    await expect(
      page.getByText('Foreign key deleted'),
    ).toBeVisible({ timeout: 30_000 });

    await expect(foreignKeyRow).toHaveCount(0);

    // Verify both definitions are now absent from persisted specification.
    const finalSpecification = await getCanonicalSpecification(
      page,
      current.modelId,
    );

    const finalRelationships =
      finalSpecification['relationships'] as unknown[];

    const finalForeignKeys =
      finalSpecification['foreign_keys'] as unknown[];

    expect(
      finalRelationships,
      'No relationship should remain after deletion',
    ).toHaveLength(0);

    expect(
      finalForeignKeys,
      'The dependent foreign key should be independently removable after relationship deletion',
    ).toHaveLength(0);

    await attachEvidence(
      testInfo,
      'ms14-08-relationship-dependency-deletion-evidence.json',
      {
        model_id: current.modelId,
        relationship: {
          source_entity: PARENT_ENTITY,
          target_entity: CHILD_ENTITY,
          type: 'ONE_TO_MANY',
        },
        foreign_key: {
          source_entity: CHILD_ENTITY,
          source_field: CHILD_FK_FIELD,
          target_entity: PARENT_ENTITY,
          target_field: PARENT_FIELD,
        },
        relationship_deleted: true,
        foreign_key_preserved_after_relationship_deletion: true,
        foreign_key_deleted_after_dependency_release: true,
        final_relationship_count: finalRelationships.length,
        final_foreign_key_count: finalForeignKeys.length,
      },
    );
  });

  test('MS14-01: Create relationship with valid FK and verify acceptance', async ({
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
      page.getByText('Generation completed', {
        exact: true,
      }),
    ).toBeVisible({ timeout: 240_000 });

    await expect(page).toHaveURL(
      new RegExp(
        `/workspace/${current.modelId}/data-model/generate/[^/]+$`,
      ),
      { timeout: 60_000 },
    );

    const match = page.url().match(
      /\/data-model\/generate\/([^/]+)$/,
    );

    expect(
      match,
      'Expected job ID in job-specific Generate URL',
    ).not.toBeNull();

    const jobId = match![1];
    const job = await getGenerationJob(
      page,
      current.modelId,
      jobId,
    );

    expect(job.data_model_id).toBe(current.modelId);
    expect(job.job_id).toBe(jobId);
    expect(job.status).toBe('COMPLETED');
    expect(job.total_target_rows).toBe(TARGET_ROWS * 2);
    expect(job.total_generated_rows).toBe(TARGET_ROWS * 2);
    expect(job.progress).toBe(1);

    const validation = await runGenerationValidation(
      page,
      current.modelId,
      jobId,
    );
    const ruleResults =
      validation.validation?.evidence?.rule_results ?? [];

    const relationshipRules = ruleResults.filter(
      (rule) => rule.category === 'RELATIONSHIP_CARDINALITY',
    );

    expect(
      relationshipRules.length,
      'Expected a relationship cardinality validation result',
    ).toBeGreaterThan(0);

    expect(
      relationshipRules.every(
        (rule) =>
          rule.status === 'PASSED' &&
          rule.evaluated !== false,
      ),
      'Every relationship cardinality rule should pass',
    ).toBe(true);

    const parentData = await getGeneratedArtifact(
      page,
      current.modelId,
      jobId,
      PARENT_ENTITY,
    );

    const childData = await getGeneratedArtifact(
      page,
      current.modelId,
      jobId,
      CHILD_ENTITY,
    );

    expect(parentData.entity_name).toBe(PARENT_ENTITY);
    expect(parentData.total_rows).toBe(TARGET_ROWS);
    expect(parentData.rows).toHaveLength(TARGET_ROWS);
    expect(parentData.columns).toContain(PARENT_FIELD);

    expect(childData.entity_name).toBe(CHILD_ENTITY);
    expect(childData.total_rows).toBe(TARGET_ROWS);
    expect(childData.rows).toHaveLength(TARGET_ROWS);
    expect(childData.columns).toContain(CHILD_ID_FIELD);
    expect(childData.columns).toContain(CHILD_FK_FIELD);

    const parentKeys = new Set(
      parentData.rows.map((row) => row[PARENT_FIELD]),
    );

    expect(parentKeys.size).toBe(TARGET_ROWS);

    const childReferences = childData.rows.map(
      (row) => row[CHILD_FK_FIELD],
    );

    expect(
      childReferences.every(
        (reference) =>
          reference !== null &&
          reference !== undefined &&
          reference !== '',
      ),
      'Mandatory child participation requires every child to reference a parent',
    ).toBe(true);

    const danglingReferences = childReferences.filter(
      (reference) => !parentKeys.has(reference),
    );

    expect(
      danglingReferences,
      'Every generated child reference must resolve to a generated parent key',
    ).toEqual([]);

    await attachEvidence(testInfo, 'ms14-relationship-evidence.json', {
      model_id: current.modelId,
      job_id: jobId,
      relationship: {
        source_entity: PARENT_ENTITY,
        target_entity: CHILD_ENTITY,
        type: 'ONE_TO_MANY',
        source_participation: 'OPTIONAL',
        target_participation: 'MANDATORY',
      },
      parent: {
        entity_name: parentData.entity_name,
        total_rows: parentData.total_rows,
        distinct_keys: parentKeys.size,
      },
      child: {
        entity_name: childData.entity_name,
        total_rows: childData.total_rows,
        non_null_references: childReferences.filter(
          (reference) =>
            reference !== null &&
            reference !== undefined &&
            reference !== '',
        ).length,
        dangling_references: danglingReferences.length,
      },
      relationship_rules: relationshipRules,
    });

    // Continue through the actual Generate workflow action.
    await page.getByRole('button', {
      name: 'Continue to Results',
      exact: true,
    }).click();

    await expect(page).toHaveURL(
      new RegExp(
        `/workspace/${current.modelId}/data-model/results/${jobId}$`,
      ),
      { timeout: 60_000 },
    );

    // Open the dedicated validation analysis from the Results page.
    const validationAnalysisButton = page.getByRole('button', {
      name: 'Open validation analysis',
    });

    await expect(validationAnalysisButton).toBeVisible({
      timeout: 60_000,
    });
    await validationAnalysisButton.click();

    await expect(page).toHaveURL(/\/validation-analysis$/, {
      timeout: 60_000,
    });

    const relationshipSection = page.locator(
      'details.category-panel',
    ).filter({
      hasText: 'Relationship cardinality',
    });

    await expect(relationshipSection).toBeVisible({
      timeout: 60_000,
    });

    await relationshipSection.locator('summary').click();

    await expect(
      relationshipSection.getByText('Relationship cardinality', {
        exact: true,
      }),
    ).toBeVisible();

    await expect(
      relationshipSection.getByText('Passed', {
        exact: true,
      }).first(),
    ).toBeVisible();

    const relationshipTable = relationshipSection.locator(
      'app-workspace-simple-table',
    );

    await expect(relationshipTable).toBeVisible();

    await expect(relationshipTable).toContainText(PARENT_ENTITY);
    await expect(relationshipTable).toContainText(CHILD_ENTITY);
    await expect(relationshipTable).toContainText('ONE_TO_MANY');
  });

  test('MS14-05: Verify ONE_TO_ONE cardinality against generated data', async ({
    page,
  }, testInfo) => {
    const current = requireScenario();

    // Open Parent and its relationship inspector.
    await page.goto(`/workspace/${current.modelId}/model-studio`);

    const parentNode = page
      .locator('app-model-studio-entity-node')
      .filter({ hasText: PARENT_ENTITY });

    await expect(parentNode).toHaveCount(1);
    await parentNode.click();

    const inspector = page.locator(
      'app-model-studio-entity-inspector',
    );

    await inspector.getByRole('button', {
      name: 'Foreign Keys',
      exact: true,
    }).click();

    await inspector.getByRole('button', {
      name: /Relationships/,
    }).click();

    const relationshipInspector = inspector.locator(
      'app-inspector-relationships',
    );

    const relationshipRow = relationshipInspector.locator(
      'app-inspector-row',
    );

    await expect(relationshipRow).toHaveCount(1);

    // Change the relationship from ONE_TO_MANY to ONE_TO_ONE.
    await relationshipRow.locator(
      'button.inspector-row-edit',
    ).click();

    const dialog = page.getByRole('dialog', {
      name: 'Edit Relationship',
      exact: true,
    });

    await expect(dialog).toBeVisible();

    const oneToOneOption = dialog.locator(
      'button.relationship-option',
    ).filter({
      hasText: 'One-to-One',
    });

    await expect(oneToOneOption).toBeVisible();
    await oneToOneOption.click();

    await expect(oneToOneOption).toHaveClass(
      /relationship-option--selected/,
    );

    await dialog.locator('button.save-button').click();

    await expect(dialog).toBeHidden();

    await expect(
      page.getByText('Relationship updated'),
    ).toBeVisible({ timeout: 30_000 });

    // Verify the saved relationship type.
    const specification = await getCanonicalSpecification(
      page,
      current.modelId,
    );

    const relationships = specification[
      'relationships'
    ] as Array<Record<string, unknown>>;

    expect(relationships).toHaveLength(1);
    expect(relationships[0]['type']).toBe('ONE_TO_ONE');

    // Generate through the actual UI workflow.
    await page.goto(generationUrl(current.modelId));

    await page.getByRole('button', {
      name: 'Start Generation',
      exact: true,
    }).click();

    await expect(
      page.getByText('Generation completed', {
        exact: true,
      }),
    ).toBeVisible({ timeout: 240_000 });

    const match = page.url().match(
      /\/data-model\/generate\/([^/]+)$/,
    );

    expect(
      match,
      'Expected job ID after generation',
    ).not.toBeNull();

    const jobId = match![1];

    const job = await getGenerationJob(
      page,
      current.modelId,
      jobId,
    );

    expect(job.status).toBe('COMPLETED');
    expect(job.total_target_rows).toBe(TARGET_ROWS * 2);
    expect(job.total_generated_rows).toBe(TARGET_ROWS * 2);

    // Inspect relationship cardinality validation evidence.
    const validation = await runGenerationValidation(
      page,
      current.modelId,
      jobId,
    );
    const ruleResults =
      validation.validation?.evidence?.rule_results ?? [];

    const relationshipRules = ruleResults.filter(
      (rule) =>
        rule.category === 'RELATIONSHIP_CARDINALITY',
    );

    expect(relationshipRules).toHaveLength(1);

    const relationshipRule = relationshipRules[0];

    expect(relationshipRule.status).toBe('PASSED');
    expect(relationshipRule.evaluated).not.toBe(false);
    expect(relationshipRule.details?.['type']).toBe(
      'ONE_TO_ONE',
    );
    expect(
      relationshipRule.details?.[
        'duplicate_child_reference_rows'
      ],
    ).toBe(0);

    // Inspect the actual generated datasets.
    const parentData = await getGeneratedArtifact(
      page,
      current.modelId,
      jobId,
      PARENT_ENTITY,
    );

    const childData = await getGeneratedArtifact(
      page,
      current.modelId,
      jobId,
      CHILD_ENTITY,
    );

    expect(parentData.rows).toHaveLength(TARGET_ROWS);
    expect(childData.rows).toHaveLength(TARGET_ROWS);

    const parentKeys = parentData.rows.map(
      (row) => row[PARENT_FIELD],
    );

    const childReferences = childData.rows.map(
      (row) => row[CHILD_FK_FIELD],
    );

    // Every child must reference an existing parent.
    expect(
      childReferences.every(
        (reference) =>
          reference !== null &&
          reference !== undefined &&
          reference !== '',
      ),
    ).toBe(true);

    expect(
      childReferences.every(
        (reference) => parentKeys.includes(reference),
      ),
    ).toBe(true);

    // ONE_TO_ONE: no parent may be referenced by multiple children.
    const uniqueChildReferences = new Set(childReferences);

    expect(
      uniqueChildReferences.size,
      'ONE_TO_ONE requires each generated child reference to be unique',
    ).toBe(childReferences.length);

    await attachEvidence(
      testInfo,
      'ms14-05-one-to-one-cardinality-evidence.json',
      {
        model_id: current.modelId,
        job_id: jobId,
        relationship_type: 'ONE_TO_ONE',
        parent_rows: parentData.total_rows,
        child_rows: childData.total_rows,
        distinct_parent_keys: new Set(parentKeys).size,
        child_references: childReferences.length,
        distinct_child_references: uniqueChildReferences.size,
        duplicate_child_references:
          childReferences.length - uniqueChildReferences.size,
        dangling_references: childReferences.filter(
          (reference) => !parentKeys.includes(reference),
        ).length,
        relationship_rule: relationshipRule,
      },
    );

    // Verify the Results workflow.
    await page.getByRole('button', {
      name: 'Continue to Results',
      exact: true,
    }).click();

    await expect(page).toHaveURL(
      new RegExp(
        `/workspace/${current.modelId}/data-model/results/${jobId}$`,
      ),
      { timeout: 60_000 },
    );

    const validationButton = page.getByRole('button', {
      name: 'Open validation analysis',
    });

    await expect(validationButton).toBeVisible();
    await validationButton.click();

    await expect(page).toHaveURL(/\/validation-analysis$/);

    const relationshipSection = page.locator(
      'details.category-panel',
    ).filter({
      hasText: 'Relationship cardinality',
    });

    await expect(relationshipSection).toBeVisible();
    await relationshipSection.locator('summary').click();

    await expect(
      relationshipSection.getByText('Passed', {
        exact: true,
      }).first(),
    ).toBeVisible();

    await expect(relationshipSection).toContainText(
      'ONE_TO_ONE',
    );
  });


  test(
    'MS14-07: Verify mandatory target participation against generated data',
    async ({ page }, testInfo) => {
      const current = requireScenario();

      // Generate through the actual UI workflow.
      await page.goto(generationUrl(current.modelId));
      await page.getByRole('button', {
        name: 'Start Generation',
        exact: true,
      }).click();

      await expect(
        page.getByText('Generation completed', {
          exact: true,
        }),
      ).toBeVisible({ timeout: 240_000 });

      const match = page.url().match(
        /\/data-model\/generate\/([^/]+)$/,
      );
      expect(
        match,
        'Expected job ID after generation',
      ).not.toBeNull();

      const jobId = match![1];
      const job = await getGenerationJob(
        page,
        current.modelId,
        jobId,
      );

      expect(job.status).toBe('COMPLETED');
      expect(job.total_target_rows).toBe(TARGET_ROWS * 2);
      expect(job.total_generated_rows).toBe(TARGET_ROWS * 2);

      // Verify persisted relationship validation evidence.
      const validation = await runGenerationValidation(
        page,
        current.modelId,
        jobId,
      );
      const ruleResults = validation.validation?.evidence?.rule_results ?? [];
      const relationshipRules = ruleResults.filter(
        (rule) => rule.category === 'RELATIONSHIP_CARDINALITY',
      );

      expect(relationshipRules).toHaveLength(1);
      const relationshipRule = relationshipRules[0];

      expect(relationshipRule.status).toBe('PASSED');
      expect(relationshipRule.evaluated).not.toBe(false);
      expect(relationshipRule.details?.['target_participation']).toBe(
        'MANDATORY',
      );
      expect(
        relationshipRule.details?.['child_null_count'],
      ).toBe(0);

      expect(
        relationshipRule.details?.['dangling_reference_count'],
      ).toBe(0);

      // Verify the actual generated Parent and Child datasets.
      const parentData = await getGeneratedArtifact(
        page,
        current.modelId,
        jobId,
        PARENT_ENTITY,
      );
      const childData = await getGeneratedArtifact(
        page,
        current.modelId,
        jobId,
        CHILD_ENTITY,
      );

      expect(parentData.rows).toHaveLength(TARGET_ROWS);
      expect(childData.rows).toHaveLength(TARGET_ROWS);

      const parentKeys = parentData.rows.map(
        (row) => row[PARENT_FIELD],
      );
      const validParentKeys = parentKeys.filter(
        (key): key is string =>
          typeof key === 'string' && key !== '',
      );

      expect(validParentKeys).toHaveLength(TARGET_ROWS);
      expect(new Set(validParentKeys).size).toBe(TARGET_ROWS);

      const childReferences = childData.rows.map(
        (row) => row[CHILD_FK_FIELD],
      );
      const validChildReferences = childReferences.filter(
        (reference): reference is string =>
          typeof reference === 'string' && reference !== '',
      );

      expect(
        validChildReferences,
        'Every Child must reference a Parent',
      ).toHaveLength(TARGET_ROWS);

      const parentKeySet = new Set(validParentKeys);

      for (const reference of validChildReferences) {
        expect(
          parentKeySet.has(reference),
          `Child references unknown Parent key: ${reference}`,
        ).toBe(true);
      }

      // Source participation is OPTIONAL, so unreferenced Parents are valid.
      const referencedParentKeys = new Set(validChildReferences);
      const parentsWithoutChildren = validParentKeys.filter(
        (key) => !referencedParentKeys.has(key),
      );

      await attachEvidence(
        testInfo,
        'ms14-07-mandatory-target-participation-evidence.json',
        {
          model_id: current.modelId,
          job_id: jobId,
          relationship: {
            source_entity: PARENT_ENTITY,
            target_entity: CHILD_ENTITY,
            type: 'ONE_TO_MANY',
            source_participation: 'OPTIONAL',
            target_participation: 'MANDATORY',
          },
          populations: {
            parent_rows: parentData.total_rows,
            child_rows: childData.total_rows,
          },
          coverage: {
            distinct_parent_keys: new Set(validParentKeys).size,
            distinct_referenced_parent_keys: referencedParentKeys.size,
            parents_without_children: parentsWithoutChildren.length,
            child_rows_without_parent_reference: childReferences.filter(
              (reference) =>
                reference === null ||
                reference === undefined ||
                reference === '',
            ).length,
          },
          relationship_rule: relationshipRule,
          generation_status: job.status,
        },
      );
    },
  );

  test(
    'MS14-08: Allow optional participation when Parents have no Children',
    async ({ page }, testInfo) => {
      const current = requireScenario();

      await page.goto(generationUrl(current.modelId));

      await page.getByRole('button', {
        name: 'Start Generation',
        exact: true,
      }).click();

      await expect(
        page.getByText('Generation completed', { exact: true }),
      ).toBeVisible({ timeout: 240_000 });

      const match = page.url().match(
        /\/data-model\/generate\/([^/]+)$/,
      );
      expect(match, 'Expected job ID after generation').not.toBeNull();

      const jobId = match![1];
      const job = await getGenerationJob(page, current.modelId, jobId);

      expect(job.status).toBe('COMPLETED');
      expect(job.total_target_rows).toBe(TARGET_ROWS * 3);
      expect(job.total_generated_rows).toBe(TARGET_ROWS * 3);

      const validation = await runGenerationValidation(
        page,
        current.modelId,
        jobId,
      );
      const ruleResults = validation.validation?.evidence?.rule_results ?? [];
      const relationshipRules = ruleResults.filter(
        (rule) => rule.category === 'RELATIONSHIP_CARDINALITY',
      );

      expect(relationshipRules).toHaveLength(1);

      const relationshipRule = relationshipRules[0];
      expect(relationshipRule.status).toBe('PASSED');
      expect(relationshipRule.evaluated).not.toBe(false);
      expect(relationshipRule.details?.['source_participation']).toBe(
        'OPTIONAL',
      );
      expect(relationshipRule.details?.['target_participation']).toBe(
        'MANDATORY',
      );
      expect(
        relationshipRule.details?.['parents_without_children'],
      ).toBeGreaterThanOrEqual(TARGET_ROWS);

      const parentData = await getGeneratedArtifact(
        page, current.modelId, jobId, PARENT_ENTITY,
      );
      const childData = await getGeneratedArtifact(
        page, current.modelId, jobId, CHILD_ENTITY,
      );

      expect(parentData.rows).toHaveLength(TARGET_ROWS * 2);
      expect(childData.rows).toHaveLength(TARGET_ROWS);

      const parentKeys = parentData.rows
        .map((row) => row[PARENT_FIELD])
        .filter(
          (key): key is string =>
            typeof key === 'string' && key !== '',
        );

      expect(parentKeys).toHaveLength(TARGET_ROWS * 2);
      expect(new Set(parentKeys).size).toBe(TARGET_ROWS * 2);

      const parentKeySet = new Set(parentKeys);
      const childReferences = childData.rows.map(
        (row) => row[CHILD_FK_FIELD],
      );

      const validChildReferences = childReferences.filter(
        (reference): reference is string =>
          typeof reference === 'string' && reference !== '',
      );

      expect(
        validChildReferences,
        'Every Child must reference a Parent',
      ).toHaveLength(TARGET_ROWS);

      for (const reference of validChildReferences) {
        expect(parentKeySet.has(reference)).toBe(true);
      }

      const referencedParentKeys = new Set(validChildReferences);
      const parentsWithoutChildren = parentKeys.filter(
        (key) => !referencedParentKeys.has(key),
      );

      expect(parentsWithoutChildren.length).toBeGreaterThanOrEqual(
        TARGET_ROWS,
      );

      await attachEvidence(
        testInfo,
        'ms14-08-optional-participation-evidence.json',
        {
          model_id: current.modelId,
          job_id: jobId,
          relationship: {
            source_entity: PARENT_ENTITY,
            target_entity: CHILD_ENTITY,
            type: 'ONE_TO_MANY',
            source_participation: 'OPTIONAL',
            target_participation: 'MANDATORY',
          },
          populations: {
            parent_rows: parentData.total_rows,
            child_rows: childData.total_rows,
          },
          coverage: {
            distinct_parent_keys: parentKeySet.size,
            distinct_referenced_parent_keys: referencedParentKeys.size,
            parents_without_children: parentsWithoutChildren.length,
          },
          relationship_rule: relationshipRule,
          generation_status: job.status,
        },
      );
    },
  );

  test(
    'MS14-06: Reject allocation that cannot satisfy mandatory source participation',
    async ({ page }, testInfo) => {
      const current = requireScenario();

      await page.goto(
        `/workspace/${current.modelId}/data-model/population`,
      );

      await expect(page).toHaveURL(
        new RegExp(
          `/workspace/${current.modelId}/data-model/population$`,
        ),
      );

      await expect(
        page.getByRole('heading', {
          name: 'Population Plan',
          exact: true,
        }),
      ).toBeVisible();

      const targetInput = page.locator('#population-target');
      await expect(targetInput).toBeVisible();

      // Child is first in the imported specification and is SCALABLE.
      // Parent is FIXED at 12. Mandatory source participation requires
      // at least 12 Child rows, making the minimum combined total 24.
      await targetInput.fill('23');

      await page.locator('.population-target-button').click();

      const candidateHeading = page.locator(
        '.candidate-decision-header strong',
      );

      await expect(candidateHeading).toBeVisible({
        timeout: 60_000,
      });

      await expect(candidateHeading).toHaveText(
        'Target cannot be achieved with this driver',
      );

      const candidateStatus = page.locator(
        '.candidate-decision-status',
      );

      await expect(candidateStatus).toHaveText('INFEASIBLE');

      const candidateReason = page.locator(
        '.candidate-decision-reason',
      ).first();

      await expect(candidateReason).toBeVisible();

      const expectedReason =
        'Target 23 is below the minimum required population of 24.';

      await expect(candidateReason).toContainText(expectedReason);

      // Confirm the intended entity was selected as the population driver.
      const candidateCard = page.locator(
        '.candidate-decision-card',
      );

      await expect(candidateCard).toContainText(CHILD_ENTITY);
      await expect(candidateCard).toContainText('23');

      await attachEvidence(
        testInfo,
        'ms14-06-mandatory-source-participation-evidence.json',
        {
          model_id: current.modelId,
          relationship: {
            source_entity: PARENT_ENTITY,
            target_entity: CHILD_ENTITY,
            type: 'ONE_TO_MANY',
            source_participation: 'MANDATORY',
            target_participation: 'MANDATORY',
          },
          populations: {
            parent: {
              entity: PARENT_ENTITY,
              count: TARGET_ROWS,
              scaling: 'FIXED',
            },
            child: {
              entity: CHILD_ENTITY,
              baseline_count: TARGET_ROWS,
              scaling: 'SCALABLE',
              minimum_required: TARGET_ROWS,
            },
          },
          allocation: {
            requested_target: 23,
            selected_driver: CHILD_ENTITY,
            minimum_required_total: 24,
            status: 'INFEASIBLE',
            reason: expectedReason,
          },
          generation_blocked: true,
        },
      );

      // An infeasible candidate must not be accepted into generation.
      await page.getByRole('button', {
        name: 'Review & Accept Plan',
        exact: true,
      }).click();

      await expect(page).toHaveURL(
        new RegExp(
          `/workspace/${current.modelId}/data-model/population$`,
        ),
      );

      await expect(
        page.getByRole('heading', {
          name: 'Population Plan',
          exact: true,
        }),
      ).toBeVisible();
    },
  );

});
