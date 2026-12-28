/**
 * specification-replacement-confirmation.spec.ts
 *
 * Author:
 * -------
 * FORGE Project
 *
 * Purpose:
 * --------
 * Validates specification replacement workflows through the FORGE UI.
 *
 * Responsibilities:
 * ------------------
 * - Exercise replacement of specification CSV sections.
 * - Verify validation, preview, and application behaviour.
 * - Check preservation of canonical specification content and data integrity.
 */

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { test, expect } from '../workspace/workspace.fixtures';
import type { Page } from '@playwright/test';

function readCanonicalCsv(fileName: string): string {
  return readFileSync(
    resolve(
      __dirname,
      '../../public/assets/forge-samples/aerospace',
      fileName,
    ),
    'utf8',
  )
    .replace(/^\uFEFF/, '')
    .replace(/\r\n/g, '\n')
    .trimEnd();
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

  expect(session?.accessToken).toBeTruthy();
  expect(session?.tokenType).toBe('Bearer');

  return {
    Authorization: `${session!.tokenType} ${session!.accessToken}`,
  };
}

async function exportPersistedSpecification(
  page: Page,
  modelId: string,
): Promise<Record<string, string>> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/specification/replacement/export`,
    { headers: await getApiAuthorizationHeaders(page) },
  );

  expect(response.status()).toBe(200);
  return await response.json() as Record<string, string>;
}


async function getPersistedSpecification(
  page: Page,
  modelId: string,
): Promise<Record<string, unknown>> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/specification`,
    { headers: await getApiAuthorizationHeaders(page) },
  );

  expect(response.status()).toBe(200);
  return await response.json() as Record<string, unknown>;
}

async function savePersistedSpecification(
  page: Page,
  modelId: string,
  specification: Record<string, unknown>,
): Promise<Record<string, unknown>> {
  const origin = new URL(page.url()).origin;
  const response = await page.context().request.put(
    `${origin}/api/v1/data-models/${modelId}/specification`,
    {
      headers: await getApiAuthorizationHeaders(page),
      data: specification,
    },
  );

  expect(response.status()).toBe(200);
  return await response.json() as Record<string, unknown>;
}

type ReplacementCsv = {
  entities: string;
  fields_and_keys: string;
  foreign_keys: string;
  relationships: string;
  constraints: string;
};

function canonicalReplacementCsv(): ReplacementCsv {
  return {
    entities: readCanonicalCsv('01_entities.csv'),
    fields_and_keys: readCanonicalCsv('02_fields_and_keys.csv'),
    foreign_keys: readCanonicalCsv('03_foreign_keys.csv'),
    relationships: readCanonicalCsv('04_relationships.csv'),
    constraints: readCanonicalCsv('05_constraints.csv'),
  };
}

async function prepareReplacementFromCsv(
  page: Page,
  modelId: string,
  csv: ReplacementCsv,
): Promise<void> {
  const sectionValues: Record<string, string> = {
    Entities: csv.entities,
    'Fields & Keys': csv.fields_and_keys,
    'Foreign Keys': csv.foreign_keys,
    Relationships: csv.relationships,
    Constraints: csv.constraints,
  };

  const editor = page.locator('#csv-section-input');

  for (const [section, value] of Object.entries(sectionValues)) {
    await page.getByRole('tab', {
      name: section,
      exact: true,
    }).click();

    await editor.fill(value);
    await expect(editor).toHaveValue(value);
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
}

async function confirmReplacementThroughUi(page: Page): Promise<void> {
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
}

function replacePatternInCanonicalFields(
  csv: ReplacementCsv,
  fieldName: string,
  pattern: string,
): number {
  const reader = csvReader(csv.fields_and_keys);
  const rows = Array.from(reader);

  const header = rows[0];
  const fieldIndex = header.indexOf('field');
  const patternIndex = header.indexOf('pattern');

  if (fieldIndex < 0 || patternIndex < 0) {
    throw new Error(
      'Canonical fields CSV does not contain field and pattern columns.',
    );
  }

  const rowIndex = rows.findIndex((row, index) =>
    index > 0 && row[fieldIndex] === fieldName
  );

  if (rowIndex < 0) {
    throw new Error(
      `Canonical Aerospace CSV does not contain ${fieldName}.`,
    );
  }

  rows[rowIndex][patternIndex] = pattern;

  const output = csvWriter(rows);
  csv.fields_and_keys = output;
  return rowIndex + 1;
}


function csvReader(value: string): string[][] {
  // Parse quoted CSV values correctly, including commas and escaped quotes.
  const lines = value.split(/\r?\n/);
  return parseCsvRows(lines);
}

function csvWriter(rows: string[][]): string {
  return serializeCsvRows(rows);
}

function parseCsvRows(lines: string[]): string[][] {
  // CSV fields in the canonical Aerospace fixture use standard quoting.
  // The parser below handles quoted commas, escaped quotes and empty cells.
  const text = lines.join('\n');
  const rows: string[][] = [];
  let row: string[] = [];
  let cell = '';
  let quoted = false;

  for (let i = 0; i < text.length; i += 1) {
    const char = text[i];

    if (quoted) {
      if (char === '"' && text[i + 1] === '"') {
        cell += '"';
        i += 1;
      } else if (char === '"') {
        quoted = false;
      } else {
        cell += char;
      }
    } else if (char === '"') {
      quoted = true;
    } else if (char === ',') {
      row.push(cell);
      cell = '';
    } else if (char === '\n') {
      row.push(cell);
      rows.push(row);
      row = [];
      cell = '';
    } else if (char !== '\r') {
      cell += char;
    }
  }

  if (quoted) {
    throw new Error('Unexpected unterminated quoted CSV value.');
  }

  if (cell.length > 0 || row.length > 0) {
    row.push(cell);
    rows.push(row);
  }

  return rows;
}

function serializeCsvRows(rows: string[][]): string {
  return rows.map((row) => row.map((value) => {
    const cell = value ?? '';
    return /[",\r\n]/.test(cell)
      ? `"${cell.replace(/"/g, '""')}"`
      : cell;
  }).join(',')).join('\n');
}

test.describe('MS24 - Replacement confirmation, persistence and stale protection', () => {
  test.beforeEach(async ({ page, workspaceModel }, testInfo) => {
    test.setTimeout(120_000);

    await workspaceModel.card.click();

    await expect(page).toHaveURL(
      /\/workspace\/[^/]+\/model-studio$/,
    );

    const modelId = new URL(page.url()).pathname.split('/')[2];
    expect(modelId).toBeTruthy();

    await testInfo.attach('specification-replacement-model', {
      body: JSON.stringify({
        modelName: workspaceModel.name,
        modelId,
      }, null, 2),
      contentType: 'application/json',
    });

    await page.getByRole('button', {
      name: /CSV Specification/,
    }).click();

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelId}/specification-wizard$`),
    );

    await expect(
      page.getByRole('heading', {
        name: 'Define your Data Model',
        exact: true,
      }),
    ).toBeVisible();

    await page.getByRole('button', {
      name: 'Load Complete Aerospace Sample',
      exact: true,
    }).click();

    // Wait for all five asynchronous sample requests and conversion to finish.
    await expect(
      page.getByRole('status').filter({
        hasText: 'All five sample sections are ready for editing.',
      }),
    ).toBeVisible();

    // Verify the editor reflects the completed sample load.
    await expect(
      page.locator('#csv-section-input'),
    ).toHaveValue(readCanonicalCsv('01_entities.csv'));
  });


  test('MS24-01: Confirms a valid replacement of all five CSV-managed sections', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    await prepareReplacementFromCsv(page, modelId, csv);
    await confirmReplacementThroughUi(page);

    const persisted = await exportPersistedSpecification(page, modelId);

    const sectionNames: Array<keyof ReplacementCsv> = [
      'entities',
      'fields_and_keys',
      'foreign_keys',
      'relationships',
      'constraints',
    ];

    const normalizeCsvRows = (value: string) =>
      csvReader(value.trim()).map((row) =>
        row.map((cell) => {
          const trimmed = cell.trim();

          if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
            try {
              return JSON.stringify(JSON.parse(trimmed));
            } catch {
              return cell;
            }
          }

          return cell;
        }),
      );

    for (const section of sectionNames) {
      expect(normalizeCsvRows(persisted[section])).toEqual(
        normalizeCsvRows(csv[section]),
      );
    }

    await testInfo.attach('ms24-01-persisted-replacement.json', {
      body: JSON.stringify({
        modelId,
        verifiedSections: sectionNames,
        allFiveSectionsMatchSubmittedCsv: sectionNames.every(
          (section) =>
            JSON.stringify(normalizeCsvRows(persisted[section])) ===
            JSON.stringify(normalizeCsvRows(csv[section])),
        ),
      }, null, 2),
      contentType: 'application/json',
    });
  });


  test('MS24-02: Preserves unrelated top-level metadata during CSV replacement', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const originalSpecification = await getPersistedSpecification(
      page,
      modelId,
    );

    const metadata = {
      marker: 'MS24-02-metadata-preservation',
      source: 'playwright-regression',
      nested: {
        owner: 'specification-replacement',
        revision: 1,
      },
    };

    const specificationWithMetadata = {
      ...originalSpecification,
      ms24_test_metadata: metadata,
    };

    const savedSpecification = await savePersistedSpecification(
      page,
      modelId,
      specificationWithMetadata,
    );

    expect(savedSpecification.ms24_test_metadata).toEqual(metadata);

    await prepareReplacementFromCsv(page, modelId, csv);
    await confirmReplacementThroughUi(page);

    const persistedSpecification = await getPersistedSpecification(
      page,
      modelId,
    );

    expect(persistedSpecification.ms24_test_metadata).toEqual(metadata);

    const persistedCsv = await exportPersistedSpecification(page, modelId);
    const sectionNames: Array<keyof ReplacementCsv> = [
      'entities',
      'fields_and_keys',
      'foreign_keys',
      'relationships',
      'constraints',
    ];

    const normalizeCsvRows = (value: string) =>
      csvReader(value.trim()).map((row) =>
        row.map((cell) => {
          const trimmed = cell.trim();

          if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
            try {
              return JSON.stringify(JSON.parse(trimmed));
            } catch {
              return cell;
            }
          }

          return cell;
        }),
      );

    for (const section of sectionNames) {
      expect(normalizeCsvRows(persistedCsv[section])).toEqual(
        normalizeCsvRows(csv[section]),
      );
    }

    await testInfo.attach('ms24-02-metadata-preservation.json', {
      body: JSON.stringify({
        modelId,
        metadataPreserved:
          JSON.stringify(persistedSpecification.ms24_test_metadata) ===
          JSON.stringify(metadata),
        verifiedSections: sectionNames,
        allFiveSectionsMatchSubmittedCsv: sectionNames.every(
          (section) =>
            JSON.stringify(normalizeCsvRows(persistedCsv[section])) ===
            JSON.stringify(normalizeCsvRows(csv[section])),
        ),
        metadata: persistedSpecification.ms24_test_metadata,
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS24-03: Cancels replacement confirmation without changing persisted specification', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const before = await exportPersistedSpecification(page, modelId);

    await prepareReplacementFromCsv(page, modelId, csv);

    const dialogPromise = page.waitForEvent('dialog');
    const clickPromise = page
      .getByRole('button', { name: 'Confirm replacement' })
      .click();

    const dialog = await dialogPromise;
    expect(dialog.type()).toBe('confirm');
    await dialog.dismiss();
    await clickPromise;

    const after = await exportPersistedSpecification(page, modelId);

    expect(after).toEqual(before);

    await testInfo.attach('ms24-03-cancelled-replacement.json', {
      body: JSON.stringify({
        modelId,
        confirmationDialogDismissed: true,
        persistedSpecificationUnchanged:
          JSON.stringify(after) === JSON.stringify(before),
        verifiedSections: Object.keys(before),
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS24-04: Rejects an invalid candidate without changing persisted specification', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const originalSpecification = await getPersistedSpecification(
      page,
      modelId,
    );

    // Reuse the MS23-06 canonical validation scenario:
    // retain the FK mapping but make its source field type incompatible.
    const rows = csvReader(csv.fields_and_keys);
    const header = rows[0];

    const entityIndex = header.indexOf('entity');
    const fieldIndex = header.indexOf('field');
    const typeIndex = header.indexOf('type');
    const identityPositionIndex = header.indexOf('identity_position');
    const identityStrategyIndex = header.indexOf('identity_strategy');
    const identityStartIndex = header.indexOf('identity_start');

    for (const index of [
      entityIndex,
      fieldIndex,
      typeIndex,
      identityPositionIndex,
      identityStrategyIndex,
      identityStartIndex,
    ]) {
      expect(index).toBeGreaterThanOrEqual(0);
    }

    const targetRowIndex = rows.findIndex((row, index) =>
      index > 0
      && row[entityIndex] === 'MANUFACTURING_PLANT'
      && row[fieldIndex] === 'BUSINESS_UNIT_ID',
    );

    expect(
      targetRowIndex,
      'Expected MANUFACTURING_PLANT.BUSINESS_UNIT_ID in the CSV fixture',
    ).toBeGreaterThan(0);

    rows[targetRowIndex][typeIndex] = 'STRING';
    rows[targetRowIndex][identityPositionIndex] = '';
    rows[targetRowIndex][identityStrategyIndex] = '';
    rows[targetRowIndex][identityStartIndex] = '';
    csv.fields_and_keys = csvWriter(rows);

    const origin = new URL(page.url()).origin;
    const headers = await getApiAuthorizationHeaders(page);

    // Obtain a matching revision and digest for the invalid candidate.
    // Preview performs structural conversion but defers canonical validation.
    const previewResponse = await page.context().request.post(
      `${origin}/api/v1/data-models/${modelId}/specification/replacement/preview`,
      {
        headers,
        data: { csv },
      },
    );

    expect(
      previewResponse.status(),
      'Invalid FK candidate should still pass CSV conversion',
    ).toBe(200);

    const preview = await previewResponse.json() as {
      base_revision: string;
      csv_digest: string;
      can_apply: boolean;
    };

    expect(preview.can_apply).toBe(true);
    expect(preview.base_revision).toMatch(/^[a-f0-9]{64}$/);
    expect(preview.csv_digest).toMatch(/^[a-f0-9]{64}$/);

    // Bypass the UI and attempt to apply the candidate directly.
    const applyResponse = await page.context().request.post(
      `${origin}/api/v1/data-models/${modelId}/specification/replacement/apply`,
      {
        headers,
        data: {
          base_revision: preview.base_revision,
          csv_digest: preview.csv_digest,
          csv,
        },
      },
    );

    expect(applyResponse.status()).toBe(422);

    const rejection = await applyResponse.json() as {
      detail: {
        message: string;
        validation: {
          can_continue: boolean;
          errors: number;
          findings: Array<{
            severity: string;
            category: string;
            title: string;
            details: string;
          }>;
        };
      };
    };

    expect(rejection.detail.message).toBe(
      'The replacement specification failed Model Validation.',
    );
    expect(rejection.detail.validation.can_continue).toBe(false);
    expect(rejection.detail.validation.errors).toBeGreaterThan(0);

    const incompatibleFinding = rejection.detail.validation.findings.find(
      (finding) =>
        finding.severity === 'error'
        && finding.category === 'Foreign Key'
        && /incompatible foreign key field types/i.test(
          `${finding.title} ${finding.details}`,
        ),
    );

    expect(
      incompatibleFinding,
      'Expected canonical validation to reject the incompatible FK types',
    ).toBeTruthy();

    // Verify that the rejected apply did not modify persisted state.
    const persistedAfter = await getPersistedSpecification(page, modelId);
    expect(persistedAfter).toEqual(originalSpecification);

    await testInfo.attach('ms24-04-invalid-candidate-rejected.json', {
      body: JSON.stringify({
        modelId,
        previewCanApply: preview.can_apply,
        applyStatus: applyResponse.status(),
        expectedApplyStatus: 422,
        validationCanContinue:
          rejection.detail.validation.can_continue,
        validationErrors: rejection.detail.validation.errors,
        incompatibleFinding,
        persistedSpecificationUnchanged:
          JSON.stringify(persistedAfter) ===
          JSON.stringify(originalSpecification),
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS24-09: Rejects repeated replacement submission without changing persisted state', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const origin = new URL(page.url()).origin;
    const headers = await getApiAuthorizationHeaders(page);
    const csv = canonicalReplacementCsv();

    const originalSpecification = await getPersistedSpecification(
      page,
      modelId,
    );

    // Obtain a revision and digest for the exact candidate being applied.
    const previewResponse = await page.context().request.post(
      `${origin}/api/v1/data-models/${modelId}/specification/replacement/preview`,
      {
        headers,
        data: { csv },
      },
    );

    expect(previewResponse.status()).toBe(200);

    const preview = await previewResponse.json() as {
      base_revision: string;
      csv_digest: string;
      can_apply: boolean;
    };

    expect(preview.can_apply).toBe(true);
    expect(preview.base_revision).toMatch(/^[a-f0-9]{64}$/);
    expect(preview.csv_digest).toMatch(/^[a-f0-9]{64}$/);

    const applyRequest = {
      base_revision: preview.base_revision,
      csv_digest: preview.csv_digest,
      csv,
    };

    // First submission must commit the replacement successfully.
    const firstApplyResponse = await page.context().request.post(
      `${origin}/api/v1/data-models/${modelId}/specification/replacement/apply`,
      {
        headers,
        data: applyRequest,
      },
    );

    expect(
      firstApplyResponse.status(),
      'The initial replacement should succeed',
    ).toBe(200);

    const firstApplyResult = await firstApplyResponse.json() as {
      applied: boolean;
      specification_revision: string;
    };

    expect(firstApplyResult.applied).toBe(true);
    expect(firstApplyResult.specification_revision).toMatch(
      /^[a-f0-9]{64}$/,
    );

    const persistedAfterFirstApply = await getPersistedSpecification(
      page,
      modelId,
    );

    // Replay the exact same request with its original base revision.
    const replayResponse = await page.context().request.post(
      `${origin}/api/v1/data-models/${modelId}/specification/replacement/apply`,
      {
        headers,
        data: applyRequest,
      },
    );

    expect(
      replayResponse.status(),
      'A repeated submission must be rejected as stale',
    ).toBe(409);

    const replayResult = await replayResponse.json() as {
      detail: string;
    };

    expect(replayResult.detail).toBe(
      'The specification changed after preview. Refresh the preview before applying the replacement.',
    );

    // Rejected replay must not alter the successfully committed specification.
    const persistedAfterReplay = await getPersistedSpecification(
      page,
      modelId,
    );

    expect(persistedAfterReplay).toEqual(persistedAfterFirstApply);
    expect(persistedAfterReplay).not.toEqual(originalSpecification);

    // Verify all five exported sections still match the submitted candidate.
    const exportedAfterReplay = await exportPersistedSpecification(
      page,
      modelId,
    );

    const normalizeCsvRows = (value: string) =>
      csvReader(value.trim()).map((row) =>
        row.map((cell) => {
          const trimmed = cell.trim();

          if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
            try {
              return JSON.stringify(JSON.parse(trimmed));
            } catch {
              return cell;
            }
          }

          return cell;
        }),
      );

    for (const section of [
      'entities',
      'fields_and_keys',
      'foreign_keys',
      'relationships',
      'constraints',
    ] as const) {
      expect(
        normalizeCsvRows(exportedAfterReplay[section]),
        `${section} should remain consistent after replay rejection`,
      ).toEqual(normalizeCsvRows(csv[section]));
    }

    await testInfo.attach('ms24-09-repeated-submission.json', {
      body: JSON.stringify({
        modelId,
        firstApplyStatus: firstApplyResponse.status(),
        firstApplySucceeded: firstApplyResult.applied,
        replayStatus: replayResponse.status(),
        replayRejectedAsStale: replayResponse.status() === 409,
        persistedStateUnchangedAfterReplay:
          JSON.stringify(persistedAfterReplay) ===
          JSON.stringify(persistedAfterFirstApply),
        allFiveSectionsConsistent: true,
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS24-05: Rejects a replacement when the persisted revision changes after preparation', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const originalSpecification = await getPersistedSpecification(
      page,
      modelId,
    );

    // Prepare the replacement against the current persisted revision.
    await prepareReplacementFromCsv(page, modelId, csv);

    // Simulate another writer updating the specification after preparation.
    const concurrentMetadata = {
      marker: 'MS24-05-concurrent-update',
      source: 'simulated-concurrent-writer',
    };

    const concurrentlyUpdatedSpecification = {
      ...originalSpecification,
      ms24_concurrent_update: concurrentMetadata,
    };

    const savedConcurrentSpecification = await savePersistedSpecification(
      page,
      modelId,
      concurrentlyUpdatedSpecification,
    );

    expect(savedConcurrentSpecification.ms24_concurrent_update).toEqual(
      concurrentMetadata,
    );

    // Attempt to apply the candidate prepared against the older revision.
    const applyResponsePromise = page.waitForResponse((response) =>
      response.url().includes(
        `/api/v1/data-models/${modelId}/specification/replacement/apply`,
      )
      && response.request().method() === 'POST',
    );

    page.once('dialog', async (dialog) => {
      await dialog.accept();
    });

    await page.getByRole('button', {
      name: 'Confirm replacement',
      exact: true,
    }).click();

    const applyResponse = await applyResponsePromise;
    expect(applyResponse.status()).toBe(409);

    await expect(
      page.getByText(
        'The specification changed before the replacement could be saved. Return to the CSV Wizard and prepare it again.',
        { exact: true },
      ),
    ).toBeVisible({ timeout: 30_000 });

    // The concurrent writer's update must remain intact.
    const persistedAfter = await getPersistedSpecification(page, modelId);

    expect(persistedAfter).toEqual(savedConcurrentSpecification);
    expect(persistedAfter.ms24_concurrent_update).toEqual(
      concurrentMetadata,
    );

    await testInfo.attach('ms24-05-stale-revision-rejected.json', {
      body: JSON.stringify({
        modelId,
        applyStatus: applyResponse.status(),
        expectedStatus: 409,
        concurrentUpdatePreserved:
          JSON.stringify(persistedAfter) ===
          JSON.stringify(savedConcurrentSpecification),
        staleReplacementRejected: true,
        concurrentMetadata: persistedAfter.ms24_concurrent_update,
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS24-06: Rejects a candidate whose CSV content differs from the reviewed digest', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const originalSpecification = await getPersistedSpecification(
      page,
      modelId,
    );

    const origin = new URL(page.url()).origin;
    const headers = await getApiAuthorizationHeaders(page);

    const previewResponse = await page.context().request.post(
      `${origin}/api/v1/data-models/${modelId}/specification/replacement/preview`,
      {
        headers,
        data: { csv },
      },
    );

    expect(previewResponse.status()).toBe(200);

    const preview = await previewResponse.json() as {
      base_revision: string;
      csv_digest: string;
      can_apply: boolean;
    };

    expect(preview.can_apply).toBe(true);
    expect(preview.base_revision).toMatch(/^[a-f0-9]{64}$/);
    expect(preview.csv_digest).toMatch(/^[a-f0-9]{64}$/);

    // Change the reviewed CSV after preview without updating its digest.
    const modifiedCsv = {
      ...csv,
      entities: `${csv.entities}\n`,
    };

    expect(modifiedCsv.entities).not.toBe(csv.entities);

    const applyResponse = await page.context().request.post(
      `${origin}/api/v1/data-models/${modelId}/specification/replacement/apply`,
      {
        headers,
        data: {
          base_revision: preview.base_revision,
          csv_digest: preview.csv_digest,
          csv: modifiedCsv,
        },
      },
    );

    expect(applyResponse.status()).toBe(409);

    const rejection = await applyResponse.json() as {
      detail: string;
    };

    expect(rejection.detail).toBe(
      'The CSV content differs from the reviewed preview.',
    );

    const persistedAfter = await getPersistedSpecification(page, modelId);
    expect(persistedAfter).toEqual(originalSpecification);

    await testInfo.attach('ms24-06-csv-digest-mismatch.json', {
      body: JSON.stringify({
        modelId,
        previewDigest: preview.csv_digest,
        submittedCsvDiffersFromPreview: true,
        applyStatus: applyResponse.status(),
        expectedStatus: 409,
        rejectionDetail: rejection.detail,
        persistedSpecificationUnchanged:
          JSON.stringify(persistedAfter) ===
          JSON.stringify(originalSpecification),
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS24-07: Handles apply API failure without changing persisted specification', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const originalSpecification = await getPersistedSpecification(
      page,
      modelId,
    );

    await prepareReplacementFromCsv(page, modelId, csv);

    const applyUrl =
      `**/api/v1/data-models/${modelId}/specification/replacement/apply`;

    let interceptedApplyRequest = false;

    await page.route(applyUrl, async (route) => {
      interceptedApplyRequest = true;

      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'Simulated apply API failure.',
        }),
      });
    });

    const applyResponsePromise = page.waitForResponse((response) =>
      response.url().includes(
        `/api/v1/data-models/${modelId}/specification/replacement/apply`,
      )
      && response.request().method() === 'POST',
    );

    page.once('dialog', async (dialog) => {
      await dialog.accept();
    });

    await page.getByRole('button', {
      name: 'Confirm replacement',
      exact: true,
    }).click();

    const applyResponse = await applyResponsePromise;

    expect(interceptedApplyRequest).toBe(true);
    expect(applyResponse.status()).toBe(500);

    // The application displays the same actionable error in both
    // the toast notification and the inline validation area.
    await expect(
      page.locator('.toast-message').filter({
        hasText: 'Simulated apply API failure.',
      }).first(),
    ).toBeVisible({ timeout: 30_000 });

    await expect(
      page.getByText('Simulated apply API failure.', { exact: true }),
    ).toHaveCount(2);

    await expect(
      page.getByText('Specification replacement complete', { exact: true }),
    ).toHaveCount(0);

    const persistedAfter = await getPersistedSpecification(page, modelId);
    expect(persistedAfter).toEqual(originalSpecification);

    await testInfo.attach('ms24-07-apply-api-failure.json', {
      body: JSON.stringify({
        modelId,
        interceptedApplyRequest,
        applyStatus: applyResponse.status(),
        expectedStatus: 500,
        actionableErrorDisplayed: true,
        successNotificationDisplayed: false,
        persistedSpecificationUnchanged:
          JSON.stringify(persistedAfter) ===
          JSON.stringify(originalSpecification),
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS24-08: Restores all five replacement sections after a full page reload', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();
    const origin = new URL(page.url()).origin;

    await prepareReplacementFromCsv(page, modelId, csv);
    await confirmReplacementThroughUi(page);

    const persistedBeforeReload = await exportPersistedSpecification(
      page,
      modelId,
    );

    const sectionNames: Array<keyof ReplacementCsv> = [
      'entities',
      'fields_and_keys',
      'foreign_keys',
      'relationships',
      'constraints',
    ];

    const normalizeCsvRows = (value: string) =>
      csvReader(value.trim()).map((row) =>
        row.map((cell) => {
          const trimmed = cell.trim();

          if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
            try {
              return JSON.stringify(JSON.parse(trimmed));
            } catch {
              return cell;
            }
          }

          return cell;
        }),
      );

    // Confirm the successful replacement was persisted before reloading.
    for (const section of sectionNames) {
      expect(normalizeCsvRows(persistedBeforeReload[section])).toEqual(
        normalizeCsvRows(csv[section]),
      );
    }

    // Force a fresh application load, then open the Wizard directly.
    // No replacementCsv navigation state is supplied, so the Wizard
    // must restore its contents from the persisted export endpoint.
    await page.reload();

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelId}/model-validation$`),
    );

    await page.goto(
      `${origin}/workspace/${modelId}/specification-wizard`,
    );

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelId}/specification-wizard$`),
    );

    await expect(
      page.getByRole('heading', {
        name: 'Build your Specification',
        exact: true,
      }),
    ).toBeVisible();

    const sectionLabels: Record<keyof ReplacementCsv, string> = {
      entities: 'Entities',
      fields_and_keys: 'Fields & Keys',
      foreign_keys: 'Foreign Keys',
      relationships: 'Relationships',
      constraints: 'Constraints',
    };

    const editor = page.locator('#csv-section-input');

    for (const section of sectionNames) {
      await page.getByRole('tab', {
        name: sectionLabels[section],
        exact: true,
      }).click();

      // Verify Angular has switched to the requested CSV section.
      await expect(
        page.getByRole('tab', {
          name: sectionLabels[section],
          exact: true,
        }),
      ).toHaveAttribute('aria-selected', 'true');

      await expect(
        page.getByRole('heading', {
          name: sectionLabels[section],
          exact: true,
        }),
      ).toBeVisible();

      await expect(editor).not.toHaveValue('', { timeout: 60_000 });

      const restoredContent = await editor.inputValue();

      expect(
        normalizeCsvRows(restoredContent),
        `${section} should be restored from persisted specification`,
      ).toEqual(normalizeCsvRows(csv[section]));
    }

    const persistedAfterReload = await exportPersistedSpecification(
      page,
      modelId,
    );

    for (const section of sectionNames) {
      expect(normalizeCsvRows(persistedAfterReload[section])).toEqual(
        normalizeCsvRows(csv[section]),
      );
    }

    await testInfo.attach('ms24-08-reload-restoration.json', {
      body: JSON.stringify({
        modelId,
        fullPageReloadPerformed: true,
        wizardOpenedWithoutNavigationState: true,
        restoredSections: sectionNames,
        allFiveSectionsRestored: true,
        persistedStateVerifiedAgain: true,
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS24-10: Applies and persists a CSV replacement containing advanced patterns', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const expectedPattern = 'ORD-{0001..9999}';

    replacePatternInCanonicalFields(
      csv,
      'BUSINESS_UNIT_SEQUENCE',
      expectedPattern,
    );

    await prepareReplacementFromCsv(page, modelId, csv);
    await confirmReplacementThroughUi(page);

    const persisted = await exportPersistedSpecification(page, modelId);

    expect(persisted.fields_and_keys).toContain(expectedPattern);

    await testInfo.attach('ms24-10-persisted-advanced-pattern.json', {
      body: JSON.stringify({
        modelId,
        expectedPattern,
        persistedPatternFound:
          persisted.fields_and_keys.includes(expectedPattern),
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS24-11: Export and reload preserves advanced pattern definitions', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();
    const expectedPattern = 'BU-{0001..9999}';

    replacePatternInCanonicalFields(
      csv,
      'BUSINESS_UNIT_SEQUENCE',
      expectedPattern,
    );

    await prepareReplacementFromCsv(page, modelId, csv);
    await confirmReplacementThroughUi(page);

    const exportedBeforeReload =
      await exportPersistedSpecification(page, modelId);

    expect(exportedBeforeReload.fields_and_keys).toContain(
      'BUSINESS_UNIT_SEQUENCE',
    );
    expect(exportedBeforeReload.fields_and_keys).toContain(
      expectedPattern,
    );

    await page.reload();

    const exportedAfterReload =
      await exportPersistedSpecification(page, modelId);

    expect(exportedAfterReload).toEqual(exportedBeforeReload);
    expect(exportedAfterReload.fields_and_keys).toContain(
      'BUSINESS_UNIT_SEQUENCE',
    );
    expect(exportedAfterReload.fields_and_keys).toContain(
      'BU-{0001..9999}',
    );

    await testInfo.attach('ms24-11-export-reload-equivalence.json', {
      body: JSON.stringify({
        modelId,
        exportEquivalentAfterReload:
          JSON.stringify(exportedAfterReload) ===
          JSON.stringify(exportedBeforeReload),
        exportedSections: Object.keys(exportedAfterReload),
      }, null, 2),
      contentType: 'application/json',
    });
  });
});
