/**
 * specification-canonical-validation.spec.ts
 *
 * Purpose:
 * --------
 * Validates candidate preparation through canonical Model Validation.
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


async function postReplacementPreview(
  page: Page,
  modelId: string,
  csv: ReplacementCsv,
) {
  const origin = new URL(page.url()).origin;
  return page.context().request.post(
    `${origin}/api/v1/data-models/${modelId}/specification/replacement/preview`,
    {
      headers: await getApiAuthorizationHeaders(page),
      data: { csv },
    },
  );
}


function csvRecords(value: string): Array<Record<string, string>> {
  const rows = csvReader(value);

  if (rows.length < 2) {
    throw new Error('Expected CSV header and at least one data row.');
  }

  const headers = rows[0];

  return rows.slice(1).map((row) =>
    Object.fromEntries(
      headers.map((header, index) => [header, row[index] ?? '']),
    ),
  );
}

function specificationArray(
  specification: Record<string, unknown>,
  snakeCaseKey: string,
  camelCaseKey: string,
): Array<Record<string, any>> {
  const value =
    specification[snakeCaseKey] ?? specification[camelCaseKey];

  expect(
    Array.isArray(value),
    `Expected specification.${snakeCaseKey} to be an array`,
  ).toBe(true);

  return value as Array<Record<string, any>>;
}

function findSpecificationEntity(
  specification: Record<string, unknown>,
  entityName: string,
): Record<string, any> {
  const entities = specificationArray(
    specification,
    'entities',
    'entities',
  );

  const entity = entities.find((item) => item.name === entityName);

  expect(
    entity,
    `Expected candidate specification to contain entity ${entityName}`,
  ).toBeTruthy();

  return entity!;
}

async function prepareAndCaptureCanonicalValidation(
  page: Page,
  modelId: string,
  csv: ReplacementCsv,
): Promise<Record<string, any>> {
  const responsePromise = page.waitForResponse((response) =>
    response.url().includes(
      `/api/v1/data-models/${modelId}/specification/replacement/validate`,
    ) && response.request().method() === 'POST',
  );

  await prepareReplacementFromCsv(page, modelId, csv);

  const response = await responsePromise;
  expect(response.status()).toBe(200);

  return await response.json() as Record<string, any>;
}

function findCsvRecord(
  records: Array<Record<string, string>>,
  criteria: Record<string, string>,
): Record<string, string> {
  const result = records.find((record) =>
    Object.entries(criteria).every(
      ([key, value]) => record[key] === value,
    ),
  );

  expect(
    result,
    `Expected CSV row matching ${JSON.stringify(criteria)}`,
  ).toBeTruthy();

  return result!;
}


test.describe('MS23 - Candidate preparation and canonical validation', () => {
  test.beforeEach(async ({ page, workspaceModel }, testInfo) => {
    test.setTimeout(120_000);

    await workspaceModel.card.click();

    await expect(page).toHaveURL(
      /\/workspace\/[^/]+\/model-studio$/,
    );

    const modelId = new URL(page.url()).pathname.split('/')[2];
    expect(modelId).toBeTruthy();

    await testInfo.attach('specification-canonical-validation-model', {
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
  });


  test('MS23-01: Prepares a structurally valid candidate for Model Validation', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const payload = await prepareAndCaptureCanonicalValidation(
      page,
      modelId,
      csv,
    );

    expect(payload.validation.can_continue).toBe(true);
    expect(payload.validation.errors).toBe(0);
    expect(payload.validation.unsupported).toBe(0);
    expect(payload.specification).toBeTruthy();

    await expect(
      page.getByRole('heading', {
        name: 'Model Validation',
        exact: true,
      }),
    ).toBeVisible();

    await expect(
      page.getByText('Ready for Population', { exact: true }),
    ).toBeVisible();

    await expect(
      page.getByRole('button', {
        name: 'Confirm replacement',
        exact: true,
      }),
    ).toBeEnabled();

    await testInfo.attach('ms23-01-valid-candidate.json', {
      body: JSON.stringify({
        modelId,
        summary: payload.validation,
        candidateEntityCount: specificationArray(
          payload.specification,
          'entities',
          'entities',
        ).length,
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS23-02: Candidate specification reflects submitted entities and fields', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const payload = await prepareAndCaptureCanonicalValidation(
      page,
      modelId,
      csv,
    );

    const candidateEntities = specificationArray(
      payload.specification,
      'entities',
      'entities',
    );

    const expectedEntities = csvRecords(csv.entities);
    const expectedFields = csvRecords(csv.fields_and_keys);

    expect(candidateEntities.map((entity) => entity.name).sort()).toEqual(
      expectedEntities.map((entity) => entity.entity).sort(),
    );

    const customer = findSpecificationEntity(
      payload.specification,
      'CUSTOMER',
    );

    const customerFields = (customer.fields ?? []).map(
      (field: Record<string, any>) => field.name,
    );

    const expectedCustomerFields = expectedFields
      .filter((field) => field.entity === 'CUSTOMER')
      .map((field) => field.field);

    expect(customerFields.sort()).toEqual(
      expectedCustomerFields.sort(),
    );

    const expectedCustomer = findCsvRecord(
      expectedEntities,
      { entity: 'CUSTOMER' },
    );

    expect(customer.description ?? '').toBe(
      expectedCustomer.description ?? '',
    );

    expect(Number(customer.population?.count)).toBe(
      Number(expectedCustomer.population_count),
    );

    await testInfo.attach('ms23-02-candidate-entities-fields.json', {
      body: JSON.stringify({
        candidateEntityCount: candidateEntities.length,
        customer,
        expectedCustomerFields,
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS23-03: Preserves identity definitions and composite identity ordering', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const payload = await prepareAndCaptureCanonicalValidation(
      page,
      modelId,
      csv,
    );

    const entity = findSpecificationEntity(
      payload.specification,
      'PRODUCT_REVISION_PLANT',
    );

    expect(entity.identity?.fields).toEqual([
      'REVISION_ID',
      'PLANT_ID',
    ]);

    const fields = entity.fields as Array<Record<string, any>>;
    const revisionId = fields.find(
      (field) => field.name === 'REVISION_ID',
    );
    const plantId = fields.find(
      (field) => field.name === 'PLANT_ID',
    );

    expect(revisionId).toBeTruthy();
    expect(plantId).toBeTruthy();

    expect(revisionId!.identity?.strategy).toBe('SEQUENTIAL_ID');
    expect(plantId!.identity?.strategy).toBe('SEQUENTIAL_ID');

    const fieldRows = csvRecords(csv.fields_and_keys);
    const expectedIdentityRows = fieldRows
      .filter((row) =>
        row.entity === 'PRODUCT_REVISION_PLANT'
        && row.identity_position,
      )
      .sort(
        (a, b) =>
          Number(a.identity_position) - Number(b.identity_position),
      );

    expect(
      expectedIdentityRows.map((row) => row.field),
    ).toEqual(['REVISION_ID', 'PLANT_ID']);

    await testInfo.attach('ms23-03-composite-identity.json', {
      body: JSON.stringify({
        entity: entity.name,
        identity: entity.identity,
        fields: [revisionId, plantId],
        expectedIdentityOrder: ['REVISION_ID', 'PLANT_ID'],
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS23-04: Candidate preserves foreign-key and relationship mappings', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const payload = await prepareAndCaptureCanonicalValidation(
      page,
      modelId,
      csv,
    );

    const foreignKeys = specificationArray(
      payload.specification,
      'foreign_keys',
      'foreignKeys',
    );

    const relationships = specificationArray(
      payload.specification,
      'relationships',
      'relationships',
    );

    const compositeForeignKey = foreignKeys.find((foreignKey) =>
      foreignKey.source?.entity === 'PURCHASE_ORDER_LINE'
      && foreignKey.target?.entity === 'SUPPLIER_PART',
    );

    expect(compositeForeignKey).toBeTruthy();
    expect(compositeForeignKey!.source.fields).toEqual([
      'SUPPLIER_ID',
      'PART_ID',
    ]);
    expect(compositeForeignKey!.target.fields).toEqual([
      'SUPPLIER_ID',
      'PART_ID',
    ]);

    const expectedForeignKeyRows = csvRecords(csv.foreign_keys);
    expect(foreignKeys).toHaveLength(expectedForeignKeyRows.length);

    const retainedRelationship = relationships.find((relationship) =>
      relationship.source?.entity === 'BUSINESS_UNIT'
      && relationship.target?.entity === 'MANUFACTURING_PLANT'
      && relationship.type === 'ONE_TO_MANY',
    );

    expect(retainedRelationship).toBeTruthy();
    expect(retainedRelationship!.source_participation).toBe('MANDATORY');
    expect(retainedRelationship!.target_participation).toBe('MANDATORY');

    await testInfo.attach('ms23-04-candidate-mappings.json', {
      body: JSON.stringify({
        foreignKeyCount: foreignKeys.length,
        compositeForeignKey,
        retainedRelationship,
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS23-05: Candidate preserves submitted constraint definitions', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const payload = await prepareAndCaptureCanonicalValidation(
      page,
      modelId,
      csv,
    );

    const constraints = specificationArray(
      payload.specification,
      'constraints',
      'constraints',
    );

    const expectedConstraints = csvRecords(csv.constraints);
    expect(constraints).toHaveLength(expectedConstraints.length);

    const unitPriceConstraint = constraints.find((constraint) =>
      constraint.entity === 'SUPPLIER_PART'
      && constraint.field === 'UNIT_PRICE',
    );

    expect(unitPriceConstraint).toBeTruthy();
    expect(unitPriceConstraint!.operator).toBe('>');
    expect(Number(unitPriceConstraint!.value)).toBe(0);

    const leadTimeConstraint = constraints.find((constraint) =>
      constraint.entity === 'SUPPLIER_PART'
      && constraint.field === 'LEAD_TIME_DAYS',
    );

    expect(leadTimeConstraint).toBeTruthy();
    expect(leadTimeConstraint!.operator).toBe('>');
    expect(Number(leadTimeConstraint!.value)).toBe(0);

    await testInfo.attach('ms23-05-candidate-constraints.json', {
      body: JSON.stringify({
        candidateConstraintCount: constraints.length,
        expectedConstraintCount: expectedConstraints.length,
        unitPriceConstraint,
        leadTimeConstraint,
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS23-06: Blocks a structurally valid candidate with an incompatible foreign-key type', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();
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

    // Keep the FK mapping, but make its source type incompatible.
    // Clear identifier-only settings so CSV conversion can complete.
    rows[targetRowIndex][typeIndex] = 'STRING';
    rows[targetRowIndex][identityPositionIndex] = '';
    rows[targetRowIndex][identityStrategyIndex] = '';
    rows[targetRowIndex][identityStartIndex] = '';
    csv.fields_and_keys = csvWriter(rows);

    const payload = await prepareAndCaptureCanonicalValidation(
      page,
      modelId,
      csv,
    );

    expect(payload.validation.can_continue).toBe(false);
    expect(payload.validation.errors).toBeGreaterThan(0);

    const findings = payload.validation.findings as Array<{
      severity: string;
      category: string;
      title: string;
      details: string;
      entity?: string | null;
      field?: string | null;
    }>;

    const incompatibleFinding = findings.find((finding) =>
      finding.severity === 'error'
      && finding.category === 'Foreign Key'
      && /incompatible foreign key field types/i.test(
        `${finding.title} ${finding.details}`,
      ),
    );

    expect(
      incompatibleFinding,
      'Expected canonical validation to report incompatible FK field types',
    ).toBeTruthy();

    const confirmButton = page.getByRole('button', {
      name: 'Confirm replacement',
      exact: true,
    });

    await expect(confirmButton).toBeDisabled();

    await expect(
      page.locator('.finding-row').filter({
        hasText: /incompatible foreign key field types/i,
      }).first(),
    ).toBeVisible();

    await testInfo.attach('ms23-06-incompatible-foreign-key.json', {
      body: JSON.stringify({
        modelId,
        canContinue: payload.validation.can_continue,
        errors: payload.validation.errors,
        finding: incompatibleFinding,
        confirmationEnabled: false,
        replacementApplied: false,
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS23-08: Preserves edited CSV sections when returning from Model Validation to the Wizard', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    // Make distinct edits in multiple CSV sections.
    const entityRows = csvReader(csv.entities);
    const entityHeader = entityRows[0];
    const descriptionIndex = entityHeader.indexOf('description');
    const customerRowIndex = entityRows.findIndex((row, index) =>
      index > 0 && row[entityHeader.indexOf('entity')] === 'CUSTOMER',
    );

    expect(descriptionIndex).toBeGreaterThanOrEqual(0);
    expect(customerRowIndex).toBeGreaterThan(0);

    entityRows[customerRowIndex][descriptionIndex] =
      'MS23-08 preserved candidate description';
    csv.entities = csvWriter(entityRows);

    replacePatternInCanonicalFields(
      csv,
      'CUSTOMER_ACCOUNT_REFERENCE',
      'MS23-08-{####}',
    );

    const expectedSections: Record<string, string> = {
      Entities: csv.entities,
      'Fields & Keys': csv.fields_and_keys,
      'Foreign Keys': csv.foreign_keys,
      Relationships: csv.relationships,
      Constraints: csv.constraints,
    };

    await prepareAndCaptureCanonicalValidation(page, modelId, csv);

    await page.getByRole('button', {
      name: 'Back to CSV Wizard',
      exact: true,
    }).click();

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelId}/specification-wizard$`),
    );

    const editor = page.locator('#csv-section-input');

    for (const [section, expectedValue] of Object.entries(expectedSections)) {
      await page.getByRole('tab', {
        name: section,
        exact: true,
      }).click();

      await expect(editor).toHaveValue(expectedValue);
    }

    await testInfo.attach('ms23-08-preserved-csv-sections.json', {
      body: JSON.stringify({
        modelId,
        preservedSections: Object.keys(expectedSections),
        customerDescription: 'MS23-08 preserved candidate description',
        editedPattern: 'MS23-08-{####}',
      }, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS23-09: Validates a candidate without applying or persisting it', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const persistedBefore = await exportPersistedSpecification(
      page,
      modelId,
    );

    const payload = await prepareAndCaptureCanonicalValidation(
      page,
      modelId,
      csv,
    );

    expect(payload.validation.can_continue).toBe(true);

    const persistedAfter = await exportPersistedSpecification(
      page,
      modelId,
    );

    expect(persistedAfter).toEqual(persistedBefore);

    await expect(
      page.getByRole('button', {
        name: 'Confirm replacement',
        exact: true,
      }),
    ).toBeEnabled();

    await testInfo.attach('ms23-09-validation-without-apply.json', {
      body: JSON.stringify({
        modelId,
        canContinue: payload.validation.can_continue,
        persistedSpecificationUnchanged: true,
        replacementApplied: false,
      }, null, 2),
      contentType: 'application/json',
    });
  });


  test('MS23-07: Allows candidates with non-blocking relationship mapping warnings', async ({
    page,
  }, testInfo) => {
    test.setTimeout(180_000);

    const modelId = new URL(page.url()).pathname.split('/')[2];

    // Establish a persisted Aerospace baseline first. The relationship
    // must already exist so the CSV converter can preserve it unchanged.
    await page.goto(`/workspace/${modelId}/model-studio`);

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelId}/model-studio$`),
    );

    await page.getByRole('button', {
      name: /CSV Specification/,
    }).click();

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelId}/specification-wizard$`),
    );

    await page.getByRole('button', {
      name: 'Load Complete Aerospace Sample',
      exact: true,
    }).click();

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

    await confirmReplacementThroughUi(page);

    // Reopen the Wizard against the now-persisted baseline.
    await page.goto(`/workspace/${modelId}/model-studio`);

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelId}/model-studio$`),
    );

    await page.getByRole('button', {
      name: /CSV Specification/,
    }).click();

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelId}/specification-wizard$`),
    );

    const persistedBefore = await exportPersistedSpecification(
      page,
      modelId,
    );

    // Remove exactly one FK mapping while retaining its existing
    // relationship declaration.
    const csv = canonicalReplacementCsv();
    const foreignKeyRows = csvReader(csv.foreign_keys);
    const foreignKeyHeader = foreignKeyRows[0];

    const sourceIndex = foreignKeyHeader.indexOf('source_entity');
    const targetIndex = foreignKeyHeader.indexOf('target_entity');

    expect(sourceIndex).toBeGreaterThanOrEqual(0);
    expect(targetIndex).toBeGreaterThanOrEqual(0);

    const matchingRows = foreignKeyRows.filter((row, index) =>
      index > 0
      && row[sourceIndex] === 'MANUFACTURING_PLANT'
      && row[targetIndex] === 'BUSINESS_UNIT',
    );

    expect(
      matchingRows,
      'Expected exactly one baseline FK mapping to remove',
    ).toHaveLength(1);

    csv.foreign_keys = csvWriter(
      foreignKeyRows.filter((row, index) =>
        index === 0
        || !(
          row[sourceIndex] === 'MANUFACTURING_PLANT'
          && row[targetIndex] === 'BUSINESS_UNIT'
        ),
      ),
    );

    // Verify that the relationship declaration remains unchanged.
    const relationshipRows = csvReader(csv.relationships);
    const relationshipHeader = relationshipRows[0];

    const relationshipSourceIndex =
      relationshipHeader.indexOf('source_entity');
    const relationshipTargetIndex =
      relationshipHeader.indexOf('target_entity');

    const retainedRelationship = relationshipRows.some((row, index) =>
      index > 0
      && row[relationshipSourceIndex] === 'BUSINESS_UNIT'
      && row[relationshipTargetIndex] === 'MANUFACTURING_PLANT'
      && row[relationshipHeader.indexOf('type')] === 'ONE_TO_MANY',
    );

    expect(retainedRelationship).toBe(true);

    const validationResponsePromise = page.waitForResponse((response) =>
      response.url().includes(
        `/api/v1/data-models/${modelId}/specification/replacement/validate`,
      ) && response.request().method() === 'POST',
    );

    await prepareReplacementFromCsv(page, modelId, csv);

    const validationResponse = await validationResponsePromise;
    expect(validationResponse.status()).toBe(200);

    const payload = await validationResponse.json();
    const validation = payload.validation;

    expect(validation.can_continue).toBe(true);

    const findings = validation.findings as Array<{
      severity: string;
      category: string;
      details: string;
    }>;

    const errors = findings.filter(
      (finding) => finding.severity === 'error',
    );
    const unsupported = findings.filter(
      (finding) => finding.severity === 'unsupported',
    );
    const warnings = findings.filter(
      (finding) => finding.severity === 'warning',
    );

    expect(errors).toHaveLength(0);
    expect(unsupported).toHaveLength(0);
    expect(warnings.length).toBeGreaterThan(0);

    const relationshipWarning = warnings.find(
      (finding) =>
        finding.category === 'Relationship'
        && /foreign key mapping/i.test(finding.details),
    );

    expect(
      relationshipWarning,
      'Expected a non-blocking relationship FK mapping warning',
    ).toBeTruthy();

    // Verify the warning is actually rendered in Model Validation.
    const visibleWarning = page.locator(
      '.finding-row.finding-warning',
    ).filter({
      hasText: /foreign key mapping/i,
    });

    await expect(visibleWarning.first()).toBeVisible();

    const confirmButton = page.getByRole('button', {
      name: 'Confirm replacement',
      exact: true,
    });

    await expect(confirmButton).toBeEnabled();

    // Validation must not persist the candidate.
    const persistedAfter = await exportPersistedSpecification(
      page,
      modelId,
    );

    expect(persistedAfter).toEqual(persistedBefore);

    await testInfo.attach(
      'ms23-07-non-blocking-relationship-warning.json',
      {
        body: JSON.stringify({
          modelId,
          validationStatus: validationResponse.status(),
          canContinue: validation.can_continue,
          errors: errors.length,
          warnings: warnings.length,
          unsupported: unsupported.length,
          relationshipWarning,
          confirmationEnabled: true,
          persistedSpecificationUnchanged: true,
          replacementApplied: false,
        }, null, 2),
        contentType: 'application/json',
      },
    );
  });

  test('MS23-10: Validates advanced patterns supplied through CSV', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    replacePatternInCanonicalFields(
      csv,
      'CUSTOMER_ACCOUNT_REFERENCE',
      '(IN|US|UK)-####',
    );
    replacePatternInCanonicalFields(
      csv,
      'CUSTOMER_LEGACY_REFERENCE',
      'REF-#{2,6}',
    );
    replacePatternInCanonicalFields(
      csv,
      'BUSINESS_UNIT_SEQUENCE',
      'BU-{0001..9999}',
    );

    const validationResponsePromise = page.waitForResponse((response) =>
      response.url().includes(
        `/api/v1/data-models/${modelId}/specification/replacement/validate`,
      ) && response.request().method() === 'POST',
    );

    await prepareReplacementFromCsv(page, modelId, csv);

    const validationResponse = await validationResponsePromise;
    expect(validationResponse.status()).toBe(200);

    const payload = await validationResponse.json();
    expect(payload.validation.can_continue).toBe(true);

    const confirmButton = page.getByRole('button', {
      name: 'Confirm replacement',
      exact: true,
    });
    await expect(confirmButton).toBeEnabled();

    await testInfo.attach('ms23-10-valid-advanced-pattern-candidate.json', {
      body: JSON.stringify(payload, null, 2),
      contentType: 'application/json',
    });
  });

  test('MS23-11: Validates multiple advanced pattern fields independently', async ({
    page,
  }, testInfo) => {
    const modelId = new URL(page.url()).pathname.split('/')[2];
    const csv = canonicalReplacementCsv();

    const firstRow = replacePatternInCanonicalFields(
      csv,
      'CUSTOMER_ACCOUNT_REFERENCE',
      'ORD-{1..}',
    );

    const secondRow = replacePatternInCanonicalFields(
      csv,
      'CUSTOMER_LEGACY_REFERENCE',
      'REF-(',
    );

    const validationResponsePromise = page.waitForResponse((response) =>
      response.url().includes(
        `/api/v1/data-models/${modelId}/specification/replacement/validate`,
      ) && response.request().method() === 'POST',
    );

    await prepareReplacementFromCsv(page, modelId, csv);

    const validationResponse = await validationResponsePromise;
    expect(validationResponse.status()).toBe(200);

    const payload = await validationResponse.json();
    expect(payload.validation.can_continue).toBe(false);

    const findings = payload.validation.findings as Array<{
      severity: string;
      field: string | null;
      details: string;
    }>;

    const firstFieldFindings = findings.filter(
      (finding) =>
        finding.severity === 'error'
        && finding.field === 'CUSTOMER_ACCOUNT_REFERENCE',
    );
    const secondFieldFindings = findings.filter(
      (finding) =>
        finding.severity === 'error'
        && finding.field === 'CUSTOMER_LEGACY_REFERENCE',
    );

    expect(firstFieldFindings.length).toBeGreaterThan(0);
    expect(secondFieldFindings.length).toBeGreaterThan(0);

    const confirmButton = page.getByRole('button', {
      name: 'Confirm replacement',
      exact: true,
    });
    await expect(confirmButton).toBeDisabled();

    await testInfo.attach('ms23-11-multiple-pattern-validation.json', {
      body: JSON.stringify({
        modelId,
        expectedDiagnosticRows: [firstRow, secondRow],
        validation: payload.validation,
      }, null, 2),
      contentType: 'application/json',
    });
  });
});
