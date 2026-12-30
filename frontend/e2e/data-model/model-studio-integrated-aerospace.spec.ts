/**
 * model-studio-integrated-aerospace.spec.ts
 *
 * Purpose:
 * Integrated acceptance journey using the canonical Aerospace Enterprise Model v2.
 *
 * MS28-01: Import, validate and accept the complete Aerospace population plan.
 * MS28-02: Generate the complete multi-entity dataset and verify artifact counts.
 * MS28-03: Reload and verify persisted generation results and artifacts.
 */

import { randomUUID } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { test, expect } from '../workspace/workspace.fixtures';
import type { Page } from '@playwright/test';

interface GenerationJob {
  data_model_id: string;
  job_id: string;
  status: string;
  total_target_rows: number;
  total_generated_rows: number;
  progress: number;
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

interface ValidationRule {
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
    evidence: {
      coverage: {
        conformance_status: string;
        conformance_rules_reported: number;
        conformance_rules_failed: number;
        conformance_rules_not_evaluated: number;
        conformance_rules_passed: number;
      };
      rule_results: ValidationRule[];
    };
  } | null;
}

interface Scenario {
  modelId: string;
  modelName: string;
  jobId: string;
  expectedPopulations: Record<string, number>;
  expectedTotal: number;
}

const FIXTURE_DIRECTORY = resolve(
  __dirname,
  '../../public/assets/forge-samples/aerospace',
);

function readCanonicalCsv(fileName: string): string {
  return readFileSync(resolve(FIXTURE_DIRECTORY, fileName), 'utf8')
    .replace(/^\uFEFF/, '')
    .replace(/\r\n/g, '\n')
    .trimEnd();
}

function canonicalReplacementCsv(): Record<string, string> {
  return {
    Entities: readCanonicalCsv('01_entities.csv'),
    'Fields & Keys': readCanonicalCsv('02_fields_and_keys.csv'),
    'Foreign Keys': readCanonicalCsv('03_foreign_keys.csv'),
    Relationships: readCanonicalCsv('04_relationships.csv'),
    Constraints: readCanonicalCsv('05_constraints.csv'),
  };
}

function expectedPopulations(entitiesCsv: string): Record<string, number> {
  const lines = entitiesCsv.split('\n').filter(Boolean);
  const result: Record<string, number> = {};

  for (const line of lines.slice(1)) {
    const columns = line.split(',');
    const entity = columns[0]?.trim();
    const population = Number(columns[2]);

    if (!entity || !Number.isInteger(population) || population < 0) {
      throw new Error(`Invalid canonical entity population row: ${line}`);
    }

    result[entity] = population;
  }

  return result;
}

async function getApiAuthorizationHeaders(
  page: Page,
): Promise<Record<string, string>> {
  const session = await page.evaluate(() => {
    const stored = localStorage.getItem('forge.auth.session');
    if (!stored) return null;

    try {
      return JSON.parse(stored);
    } catch {
      return null;
    }
  });

  expect(session?.accessToken).toBeTruthy();
  expect(session?.tokenType).toBe('Bearer');

  return {
    Authorization: `${session.tokenType} ${session.accessToken}`,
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

  expect(
    response.status(),
    `Generation job request failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as GenerationJob;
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
    limit: '1',
  });

  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/generation/` +
      `${jobId}/artifacts/${encodeURIComponent(entityName)}/data?${query}`,
    { headers: await getApiAuthorizationHeaders(page) },
  );

  expect(
    response.status(),
    `${entityName} artifact request failed: ${await response.text()}`,
  ).toBe(200);

  return await response.json() as GeneratedPage;
}

async function runGenerationValidation(
  page: Page,
  modelId: string,
  jobId: string,
): Promise<ValidationReport> {
  const origin = new URL(page.url()).origin;
  const headers = await getApiAuthorizationHeaders(page);
  const endpoint =
    `${origin}/api/v1/data-models/${modelId}/generation/${jobId}/validation`;

  const startResponse = await page.context().request.post(endpoint, {
    headers,
    data: {},
  });

  expect(
    startResponse.ok(),
    `Could not start generation validation: ${await startResponse.text()}`,
  ).toBe(true);

  let terminalStatus = "";

  await expect.poll(
    async () => {
      const response = await page.context().request.get(
        `${endpoint}/status`,
        { headers },
      );

      expect(
        response.status(),
        `Validation status request failed: ${await response.text()}`,
      ).toBe(200);

      const status = await response.json() as {
        status: string;
        error?: string | null;
      };

      terminalStatus = status.status;
      return terminalStatus;
    },
    {
      message: `Validation did not reach a terminal state for job ${jobId}`,
      timeout: 240_000,
      intervals: [1_000, 2_000, 5_000],
    },
  ).toMatch(/^(COMPLETED|FAILED)$/);

  expect(
    terminalStatus,
    `Generation validation failed for job ${jobId}`,
  ).toBe("COMPLETED");

  const reportResponse = await page.context().request.get(endpoint, {
    headers,
  });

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

async function createScenarioModel(page: Page): Promise<{
  modelId: string;
  modelName: string;
}> {
  const uniqueId = `${Date.now()}-${randomUUID().slice(0, 8)}`;
  const modelName = `FORGE MS28 Aerospace E2E ${uniqueId}`;

  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();

  await page.locator('.create-dataModel-card').click();

  const dialog = page.getByRole('dialog', {
    name: 'New Data Model',
  });

  await expect(dialog).toBeVisible();
  await page.locator('#data-model-name').fill(modelName);
  await page.locator('#data-model-description').fill(
    `MS28 integrated Aerospace Enterprise Model journey ${uniqueId}`,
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

async function importCanonicalSpecification(
  page: Page,
  modelId: string,
): Promise<void> {
  await page.getByRole('button', {
    name: /CSV Specification/,
  }).click();

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/specification-wizard$`),
  );

  const sections = canonicalReplacementCsv();
  const editor = page.locator('#csv-section-input');

  for (const [section, csv] of Object.entries(sections)) {
    await page.getByRole('tab', {
      name: section,
      exact: true,
    }).click();

    await editor.fill(csv);
    await expect(editor).toHaveValue(csv);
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

  await page.goto(`/workspace/${modelId}/model-studio`);

  await expect(page).toHaveURL(
    new RegExp(`/workspace/${modelId}/model-studio$`),
    { timeout: 60_000 },
  );
}

async function continueToPopulation(
  page: Page,
  modelId: string,
): Promise<void> {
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

  await expect(
    page.getByRole('heading', {
      name: 'Population Plan',
      exact: true,
    }),
  ).toBeVisible();

  await expect(page.locator('#population-target')).toBeVisible();
}

async function deleteScenarioModel(
  page: Page,
  modelName: string,
): Promise<void> {
  await page.goto('/workspace');
  await expect(page.locator('app-workspace')).toBeVisible();

  const card = page.locator('.dataModel_card, .dataModel-card').filter({
    has: page.getByRole('heading', {
      name: modelName,
      exact: true,
    }),
  });

  const count = await card.count();
  if (count === 0) return;

  expect(count).toBe(1);

  const actionsButton = card.getByRole('button', {
    name: 'Data Model actions',
  });

  await actionsButton.click({ timeout: 8_000 });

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
  await expect(confirmation).toContainText(modelName);

  const confirmButton = confirmation.locator('button.confirm-button');
  await expect(confirmButton).toBeEnabled();
  await confirmButton.click();

  await expect(card).toHaveCount(0, { timeout: 30_000 });
}

test.describe('MS28 - Integrated Aerospace Model Studio journeys', () => {
  test.describe.configure({ timeout: 600_000 });

  test('MS28-01..03: Import, generate, verify and reload the complete Aerospace model', async ({
    page,
  }, testInfo) => {
    let modelName: string | undefined;

    try {
      const model = await createScenarioModel(page);
      modelName = model.modelName;

      const entitiesCsv = readCanonicalCsv('01_entities.csv');
      const populations = expectedPopulations(entitiesCsv);
      const expectedTotal = Object.values(populations).reduce(
        (total, value) => total + value,
        0,
      );

      expect(Object.keys(populations)).toHaveLength(17);
      expect(expectedTotal).toBe(7254);

      const scenario: Scenario = {
        modelId: model.modelId,
        modelName: model.modelName,
        jobId: '',
        expectedPopulations: populations,
        expectedTotal,
      };

      await test.step('MS28-01: Import and accept the complete Aerospace specification', async () => {
        await importCanonicalSpecification(page, scenario.modelId);
        await continueToPopulation(page, scenario.modelId);

        // Accept the original derived population plan.
        // No fixture edits or candidate redistribution are performed.
        await page.getByRole('button', {
          name: 'Review & Accept Plan',
          exact: true,
        }).click();

        await expect(page).toHaveURL(
          new RegExp(`/workspace/${scenario.modelId}/data-model/generate$`),
          { timeout: 60_000 },
        );

        await testInfo.attach('ms28-01-population-baseline.json', {
          body: JSON.stringify({
            model_id: scenario.modelId,
            entity_count: Object.keys(populations).length,
            expected_populations: populations,
            expected_total_rows: expectedTotal,
            source: 'canonical Aerospace CSV fixture',
          }, null, 2),
          contentType: 'application/json',
        });
      });

      await test.step('MS28-02: Generate and verify all Aerospace entity artifacts', async () => {
        await page.getByRole('button', {
          name: 'Start Generation',
          exact: true,
        }).click();

        await expect(
          page.getByText('Generation completed', { exact: true }),
        ).toBeVisible({ timeout: 540_000 });

        await expect(page).toHaveURL(
          new RegExp(
            `/workspace/${scenario.modelId}/data-model/generate/[^/]+$`,
          ),
          { timeout: 60_000 },
        );

        const match = page.url().match(
          /\/data-model\/generate\/([^/]+)$/,
        );

        expect(match, 'Expected job ID in generation URL').not.toBeNull();
        scenario.jobId = match![1];

        const job = await getGenerationJob(
          page,
          scenario.modelId,
          scenario.jobId,
        );

        expect(job.data_model_id).toBe(scenario.modelId);
        expect(job.job_id).toBe(scenario.jobId);
        expect(job.status).toBe('COMPLETED');
        expect(job.total_target_rows).toBe(scenario.expectedTotal);
        expect(job.total_generated_rows).toBe(scenario.expectedTotal);
        expect(job.progress).toBe(1);

        const artifactEvidence: Array<{
          entity_name: string;
          expected_rows: number;
          actual_rows: number;
          column_count: number;
          filename: string;
        }> = [];

        for (const [entityName, expectedRows] of Object.entries(
          scenario.expectedPopulations,
        )) {
          const artifact = await getGeneratedArtifact(
            page,
            scenario.modelId,
            scenario.jobId,
            entityName,
          );

          expect(artifact.entity_name).toBe(entityName);
          expect(artifact.total_rows).toBe(expectedRows);
          expect(artifact.columns.length).toBeGreaterThan(0);

          artifactEvidence.push({
            entity_name: entityName,
            expected_rows: expectedRows,
            actual_rows: artifact.total_rows,
            column_count: artifact.columns.length,
            filename: artifact.filename,
          });
        }

        expect(artifactEvidence).toHaveLength(17);

        // Run the platform's persisted generation validation against the
        // complete generated Aerospace dataset.
        const validationReport = await runGenerationValidation(
          page,
          scenario.modelId,
          scenario.jobId,
        );

        const validation = validationReport.validation;
        expect(validation).not.toBeNull();

        expect(validation!.valid).toBe(true);
        expect(validation!.entity_count).toBe(17);
        expect(validation!.expected_rows).toBe(scenario.expectedTotal);
        expect(validation!.generated_rows).toBe(scenario.expectedTotal);
        expect(validation!.error_count).toBe(0);
        expect(validation!.errors).toHaveLength(0);

        const evidence = validation!.evidence;
        const rules = evidence.rule_results ?? [];
        const coverage = evidence.coverage;

        expect(rules.length).toBeGreaterThan(0);
        expect(coverage).toBeTruthy();
        expect(coverage.conformance_status).toBe('CONFORMANT');
        expect(coverage.conformance_rules_reported).toBe(rules.length);
        expect(coverage.conformance_rules_failed).toBe(0);
        expect(coverage.conformance_rules_not_evaluated).toBe(0);
        expect(coverage.conformance_rules_passed).toBe(rules.length);

        const requiredCategories = [
          'SCHEMA',
          'IDENTITY',
          'DOMAIN',
          'POPULATION',
          'RELATIONSHIP_CARDINALITY',
        ];

        for (const category of requiredCategories) {
          const categoryRules = rules.filter(
            (rule) => rule.category === category,
          );

          expect(
            categoryRules.length,
            `Expected ${category} validation evidence`,
          ).toBeGreaterThan(0);

          expect(
            categoryRules.every(
              (rule) => rule.status === 'PASSED' && rule.evaluated !== false,
            ),
            `${category} rules must all pass and be evaluated`,
          ).toBe(true);
        }

        const constraintRules = rules.filter(
          (rule) => rule.category.toUpperCase().includes('CONSTRAINT'),
        );



        // Preserve the actual constraint-related evidence in the report.
        // Do not assume a category name that the existing tests do not define.
        expect(
          constraintRules.every(
            (rule) => rule.status === 'PASSED' && rule.evaluated !== false,
          ),
          'Any reported constraint rules must pass and be evaluated',
        ).toBe(true);

        await testInfo.attach('ms28-02-validation-evidence.json', {
          body: JSON.stringify({
            model_id: scenario.modelId,
            job_id: scenario.jobId,
            valid: validation.valid,
            entity_count: validation.entity_count,
            expected_rows: validation.expected_rows,
            generated_rows: validation.generated_rows,
            error_count: validation.error_count,
            coverage,
            categories: [...new Set(rules.map((rule) => rule.category))],
            rule_results: rules,
            constraint_rule_count: constraintRules.length,
          }, null, 2),
          contentType: 'application/json',
        });

        await testInfo.attach('ms28-02-generation-evidence.json', {
          body: JSON.stringify({
            model_id: scenario.modelId,
            job_id: scenario.jobId,
            job_status: job.status,
            total_target_rows: job.total_target_rows,
            total_generated_rows: job.total_generated_rows,
            entity_count: artifactEvidence.length,
            artifacts: artifactEvidence,
          }, null, 2),
          contentType: 'application/json',
        });

        await page.getByRole('button', {
          name: 'Continue to Results',
          exact: true,
        }).click();

        await expect(page).toHaveURL(
          new RegExp(
            `/workspace/${scenario.modelId}/data-model/results/${scenario.jobId}$`,
          ),
          { timeout: 60_000 },
        );

        const summary = page.locator('app-results-execution-summary');

        await expect(
          summary.getByText('Generation completed', { exact: true }),
        ).toBeVisible({ timeout: 60_000 });

        await expect(
          page.getByRole('heading', {
            name: 'Generated Files',
            exact: true,
          }),
        ).toBeVisible();
      });

      await test.step('MS28-03: Reload and verify persisted generation results', async () => {
        const resultsUrl =
          `/workspace/${scenario.modelId}/data-model/results/${scenario.jobId}`;

        await page.reload();

        await expect(page).toHaveURL(
          new RegExp(`${resultsUrl}$`),
          { timeout: 60_000 },
        );

        const summary = page.locator('app-results-execution-summary');

        await expect(
          summary.getByText('Generation completed', { exact: true }),
        ).toBeVisible({ timeout: 60_000 });

        const persistedJob = await getGenerationJob(
          page,
          scenario.modelId,
          scenario.jobId,
        );

        expect(persistedJob.status).toBe('COMPLETED');
        expect(persistedJob.total_target_rows).toBe(scenario.expectedTotal);
        expect(persistedJob.total_generated_rows).toBe(scenario.expectedTotal);

        for (const [entityName, expectedRows] of Object.entries(
          scenario.expectedPopulations,
        )) {
          const artifact = await getGeneratedArtifact(
            page,
            scenario.modelId,
            scenario.jobId,
            entityName,
          );

          expect(
            artifact.total_rows,
            `${entityName} population after reload`,
          ).toBe(expectedRows);
        }

        await testInfo.attach('ms28-03-persisted-results.json', {
          body: JSON.stringify({
            model_id: scenario.modelId,
            job_id: scenario.jobId,
            status: persistedJob.status,
            total_target_rows: persistedJob.total_target_rows,
            total_generated_rows: persistedJob.total_generated_rows,
            verified_entity_count: Object.keys(
              scenario.expectedPopulations,
            ).length,
            artifacts_persisted: true,
          }, null, 2),
          contentType: 'application/json',
        });
      });
    } finally {
      if (modelName) {
        await deleteScenarioModel(page, modelName);
      }
    }
  });
});
