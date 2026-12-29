/**
 * MS26 - Persistence and recovery E2E
 *
 * Purpose:
 * Verify persisted Model Studio state after successful deletions,
 * AI-reviewed entity creation, and failed mutation requests.
 */

import { test, expect } from './model-studio.fixtures';
import type { Page, Locator } from '@playwright/test';

const PROPOSAL_PATH = '/api/v1/ai/entities/propose';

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

  expect(session?.accessToken).toBeTruthy();
  expect(session?.tokenType).toBe('Bearer');

  return {
    Authorization: `${session!.tokenType} ${session!.accessToken}`,
  };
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

async function createEntity(
  page: Page,
  modelId: string,
  entityName: string,
  description: string,
): Promise<void> {
  await page.locator('app-specification-entry-panel')
    .getByRole('button', { name: /Add Entity/ })
    .click();

  const dialog = page.getByRole('dialog', {
    name: 'Add Entity',
    exact: true,
  });

  await expect(dialog).toBeVisible();
  await dialog.locator('#entity-name').fill(entityName);
  await dialog.locator('#entity-description').fill(description);
  await dialog.locator('#entity-population').fill('200');

  const responsePromise = page.waitForResponse((response) => {
    const request = response.request();
    return request.method() === 'POST' &&
      new URL(response.url()).pathname.endsWith(
        `/data-models/${modelId}/specification/entities`,
      );
  });

  await dialog.getByRole('button', {
    name: 'Add Entity',
    exact: true,
  }).click();

  const response = await responsePromise;

  expect(
    response.status(),
    `Entity creation failed: ${await response.text()}`,
  ).toBe(201);

  await expect(dialog).toBeHidden();
}

async function openEntityForEditing(
  page: Page,
  entityName: string,
): Promise<{ entityNode: Locator; editDialog: Locator }> {
  const entityNode = page.locator('app-model-studio-entity-node')
    .filter({ hasText: entityName });

  await expect(entityNode).toHaveCount(1);
  await entityNode.click();

  const inspector = page.locator('app-model-studio-entity-inspector');
  await inspector.locator('.edit-button').click();

  const editDialog = page.getByRole('dialog', {
    name: 'Edit Entity',
    exact: true,
  });

  await expect(editDialog).toBeVisible();

  return { entityNode, editDialog };
}

async function requestEntityDeletion(
  page: Page,
  editDialog: Locator,
): Promise<Locator> {
  await editDialog.locator('.delete-entity-button').click();

  const confirmation = page.getByRole('dialog', {
    name: 'Delete this Entity?',
    exact: true,
  });

  await expect(confirmation).toBeVisible();
  return confirmation;
}

async function openExistingField(
  page: Page,
  entityName: string,
  fieldName: string,
): Promise<{ inspector: Locator; fieldRow: Locator; editDialog: Locator }> {
  const entityNode = page.locator('app-model-studio-entity-node')
    .filter({ hasText: entityName });

  await expect(entityNode).toHaveCount(1);
  await entityNode.click();

  const inspector = page.locator('app-model-studio-entity-inspector');

  await inspector.getByRole('button', {
    name: 'Fields',
    exact: true,
  }).click();

  const fieldRow = inspector.locator('app-inspector-row')
    .filter({ hasText: fieldName });

  await expect(fieldRow).toHaveCount(1);
  await fieldRow.locator('button.inspector-row-edit').click();

  const editDialog = page.getByRole('dialog', {
    name: 'Edit Field',
    exact: true,
  });

  await expect(editDialog).toBeVisible();

  return { inspector, fieldRow, editDialog };
}

async function requestFieldDeletion(
  page: Page,
  editDialog: Locator,
  entityName: string,
  fieldName: string,
): Promise<Locator> {
  await editDialog.locator('.delete-field-button').click();

  const confirmation = page.getByRole('dialog', {
    name: 'Delete this Field?',
    exact: true,
  });

  await expect(confirmation).toBeVisible();
  await expect(confirmation).toContainText(`${entityName}.${fieldName}`);

  return confirmation;
}

function fieldPath(
  modelId: string,
  entityName: string,
  fieldName: string,
): string {
  return `/api/v1/data-models/${modelId}/specification/entities/` +
    `${encodeURIComponent(entityName)}/fields/${encodeURIComponent(fieldName)}`;
}

function entityPath(modelId: string, entityName: string): string {
  return `/api/v1/data-models/${modelId}/specification/entities/` +
    encodeURIComponent(entityName);
}

test.describe('MS26 - Persistence and recovery', () => {
  test.describe.configure({ timeout: 120_000 });

  test('MS26-01: Entity deletion persists after reload', async ({
    page,
    modelStudio,
  }) => {
    const entityName = `E2E_DELETE_${Date.now()}`;
    const description = `MS26 entity deletion ${entityName}`;

    await createEntity(page, modelStudio.id, entityName, description);

    const { editDialog, entityNode } = await openEntityForEditing(
      page,
      entityName,
    );

    const confirmation = await requestEntityDeletion(page, editDialog);

    const deleteResponsePromise = page.waitForResponse((response) =>
      response.request().method() === 'DELETE' &&
      new URL(response.url()).pathname.endsWith(
        entityPath(modelStudio.id, entityName),
      ),
    );

    await confirmation.getByRole('button', {
      name: 'Delete Entity',
      exact: true,
    }).click();

    const deleteResponse = await deleteResponsePromise;
    expect(deleteResponse.status()).toBe(204);

    await expect(entityNode).toHaveCount(0);

    await page.reload();

    await expect(page).toHaveURL(
      new RegExp(`/workspace/${modelStudio.id}/model-studio$`),
    );

    await expect(
      page.locator('app-model-studio-entity-node')
        .filter({ hasText: entityName }),
    ).toHaveCount(0);

    const specification = await getCanonicalSpecification(
      page,
      modelStudio.id,
    );

    expect(JSON.stringify(specification)).not.toContain(entityName);
  });

  test('MS26-02: Field deletion persists after reload', async ({
    page,
    populatedModelStudio,
  }) => {
    const entityName = 'Customer';
    const fieldName = 'CUSTOMER_NAME';

    const { editDialog } = await openExistingField(
      page,
      entityName,
      fieldName,
    );

    const confirmation = await requestFieldDeletion(
      page,
      editDialog,
      entityName,
      fieldName,
    );

    const deleteResponsePromise = page.waitForResponse((response) =>
      response.request().method() === 'DELETE' &&
      new URL(response.url()).pathname.endsWith(
        fieldPath(populatedModelStudio.id, entityName, fieldName),
      ),
    );

    await confirmation.getByRole('button', {
      name: 'Delete Field',
      exact: true,
    }).click();

    const deleteResponse = await deleteResponsePromise;
    expect(deleteResponse.status()).toBe(204);

    await page.reload();

    const { inspector } = await openExistingField(
      page,
      entityName,
      'CUSTOMER_ID',
    );

    await expect(
      inspector.locator('app-inspector-row')
        .filter({ hasText: fieldName }),
    ).toHaveCount(0);

    const specification = await getCanonicalSpecification(
      page,
      populatedModelStudio.id,
    );

    expect(JSON.stringify(specification)).not.toContain(fieldName);
  });

  test('MS26-03: Failed entity deletion preserves persisted state', async ({
    page,
    modelStudio,
  }) => {
    const entityName = `E2E_DELETE_FAIL_${Date.now()}`;
    const description = `Persisted entity after failed deletion ${entityName}`;

    await createEntity(page, modelStudio.id, entityName, description);

    const specificationBefore = await getCanonicalSpecification(
      page,
      modelStudio.id,
    );

    const { editDialog } = await openEntityForEditing(page, entityName);
    const confirmation = await requestEntityDeletion(page, editDialog);
    const deletePath = entityPath(modelStudio.id, entityName);

    await page.route(`**${deletePath}`, async (route) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'Simulated entity deletion failure',
        }),
      });
    });

    try {
      const deleteResponsePromise = page.waitForResponse((response) =>
        response.request().method() === 'DELETE' &&
        new URL(response.url()).pathname.endsWith(deletePath),
      );

      await confirmation.getByRole('button', {
        name: 'Delete Entity',
        exact: true,
      }).click();

      const deleteResponse = await deleteResponsePromise;
      expect(deleteResponse.status()).toBe(500);
    } finally {
      await page.unroute(`**${deletePath}`);
    }

    await page.reload();

    const entityNode = page.locator('app-model-studio-entity-node')
      .filter({ hasText: entityName });

    await expect(entityNode).toHaveCount(1);

    const specificationAfter = await getCanonicalSpecification(
      page,
      modelStudio.id,
    );

    expect(specificationAfter).toEqual(specificationBefore);
  });

  test('MS26-04: Failed field deletion preserves persisted state', async ({
    page,
    populatedModelStudio,
  }) => {
    const entityName = 'Customer';
    const fieldName = 'CUSTOMER_NAME';
    const deletePath = fieldPath(
      populatedModelStudio.id,
      entityName,
      fieldName,
    );

    const specificationBefore = await getCanonicalSpecification(
      page,
      populatedModelStudio.id,
    );

    const { editDialog } = await openExistingField(
      page,
      entityName,
      fieldName,
    );

    const confirmation = await requestFieldDeletion(
      page,
      editDialog,
      entityName,
      fieldName,
    );

    await page.route(`**${deletePath}`, async (route) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'Simulated field deletion failure',
        }),
      });
    });

    try {
      const deleteResponsePromise = page.waitForResponse((response) =>
        response.request().method() === 'DELETE' &&
        new URL(response.url()).pathname.endsWith(deletePath),
      );

      await confirmation.getByRole('button', {
        name: 'Delete Field',
        exact: true,
      }).click();

      const deleteResponse = await deleteResponsePromise;
      expect(deleteResponse.status()).toBe(500);
    } finally {
      await page.unroute(`**${deletePath}`);
    }

    await page.reload();

    const { fieldRow } = await openExistingField(
      page,
      entityName,
      fieldName,
    );

    await expect(fieldRow).toHaveCount(1);

    const specificationAfter = await getCanonicalSpecification(
      page,
      populatedModelStudio.id,
    );

    expect(specificationAfter).toEqual(specificationBefore);
  });

  test('MS26-05: AI-reviewed entity values persist after reload', async ({
    page,
    modelStudio,
  }) => {
    const uniqueId = Date.now();
    const edited = {
      name: `E2E_AI_REVIEWED_${uniqueId}`,
      description: 'Reviewed and amended AI-proposed entity definition.',
      population: 12_345,
    };

    await page.route(`**${PROPOSAL_PATH}`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          proposal_id: `ms26-proposal-${uniqueId}`,
          name: 'CUSTOMER',
          description: 'Enterprise customer master data.',
          population: 50_000,
          reasoning: 'Represents the enterprise customer population.',
        }),
      });
    });

    await page.locator('app-specification-entry-panel')
      .getByRole('button', { name: /Add Entity/ })
      .click();

    const dialog = page.getByRole('dialog', {
      name: 'Add Entity',
      exact: true,
    });

    await expect(dialog).toBeVisible();

    const promptEditor = page.locator(
      'app-ai-assist-panel textarea[aria-label="Describe what you want FORGE AI to propose"]',
    );

    await promptEditor.fill(
      'Create a CUSTOMER entity representing enterprise customers with 50,000 records.',
    );

    await page.getByRole('button', {
      name: 'Generate with FORGE AI',
      exact: true,
    }).click();

    const proposal = dialog.locator('.entity-ai-proposal');
    await expect(proposal).toBeVisible();
    await expect(proposal).toContainText('CUSTOMER');

    await dialog.locator('.entity-use-proposal-button').click();

    await dialog.locator('#entity-name').fill(edited.name);
    await dialog.locator('#entity-description').fill(edited.description);
    await dialog.locator('#entity-population').fill(String(edited.population));

    const createResponsePromise = page.waitForResponse((response) =>
      response.request().method() === 'POST' &&
      new URL(response.url()).pathname.endsWith(
        `/data-models/${modelStudio.id}/specification/entities`,
      ),
    );

    await dialog.getByRole('button', {
      name: 'Add Entity',
      exact: true,
    }).click();

    const createResponse = await createResponsePromise;
    expect(createResponse.status()).toBe(201);
    await expect(dialog).toBeHidden();

    await page.unroute(`**${PROPOSAL_PATH}`);
    await page.reload();

    const { entityNode } = await openEntityForEditing(page, edited.name);

    await expect(entityNode).toHaveCount(1);

    const inspector = page.locator('app-model-studio-entity-inspector');
    await expect(inspector).toContainText(edited.description);
    await expect(page.locator('app-inspector-header'))
      .toContainText(String(edited.population));

    const specification = await getCanonicalSpecification(
      page,
      modelStudio.id,
    );

    const serialized = JSON.stringify(specification);
    expect(serialized).toContain(edited.name);
    expect(serialized).toContain(edited.description);
    expect(serialized).toContain(String(edited.population));
  });

  test('MS26-06: Failed entity update preserves original values', async ({
    page,
    modelStudio,
  }) => {
    const entityName = `E2E_ENTITY_UPDATE_FAIL_${Date.now()}`;
    const originalDescription = `Original persisted description ${entityName}`;
    const updatedDescription = `Rejected update description ${entityName}`;

    await createEntity(
      page,
      modelStudio.id,
      entityName,
      originalDescription,
    );

    const specificationBefore = await getCanonicalSpecification(
      page,
      modelStudio.id,
    );

    const { editDialog } = await openEntityForEditing(page, entityName);

    await editDialog.locator('#entity-description').fill(updatedDescription);
    await editDialog.locator('#entity-population').fill('750');

    const updatePath = new RegExp(
      `/api/v1/data-models/${modelStudio.id}/specification/entities/` +
      `${encodeURIComponent(entityName)}$`,
    );

    await page.route(updatePath, async (route) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'Simulated entity update failure',
        }),
      });
    });

    try {
      const updateResponsePromise = page.waitForResponse((response) =>
        response.request().method() === 'PUT' &&
        new URL(response.url()).pathname.endsWith(
          entityPath(modelStudio.id, entityName),
        ),
      );

      await editDialog.getByRole('button', {
        name: 'Save Changes',
        exact: true,
      }).click();

      const updateResponse = await updateResponsePromise;
      expect(updateResponse.status()).toBe(500);
    } finally {
      await page.unroute(updatePath);
    }

    await page.reload();

    const { entityNode } = await openEntityForEditing(page, entityName);
    await expect(entityNode).toHaveCount(1);

    const inspector = page.locator('app-model-studio-entity-inspector');
    await expect(inspector).toContainText(originalDescription);
    await expect(inspector).not.toContainText(updatedDescription);
    await expect(page.locator('app-inspector-header')).toContainText('200');

    const specificationAfter = await getCanonicalSpecification(
      page,
      modelStudio.id,
    );

    expect(specificationAfter).toEqual(specificationBefore);
  });

  test('MS26-07: Failed field update preserves original values', async ({
    page,
    populatedModelStudio,
  }) => {
    const entityName = 'Customer';
    const fieldName = 'CUSTOMER_NAME';

    const specificationBefore = await getCanonicalSpecification(
      page,
      populatedModelStudio.id,
    );

    const { editDialog } = await openExistingField(
      page,
      entityName,
      fieldName,
    );

    await expect(editDialog.locator('#minimum-length')).toHaveValue('8');
    await expect(editDialog.locator('#maximum-length')).toHaveValue('40');

    await editDialog.locator('#minimum-length').fill('10');
    await editDialog.locator('#maximum-length').fill('32');

    const updatePath = new RegExp(
      `/api/v1/data-models/${populatedModelStudio.id}/specification/entities/` +
      `${encodeURIComponent(entityName)}/fields/${encodeURIComponent(fieldName)}$`,
    );

    await page.route(updatePath, async (route) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'Simulated field update failure',
        }),
      });
    });

    try {
      const updateResponsePromise = page.waitForResponse((response) =>
        response.request().method() === 'PUT' &&
        new URL(response.url()).pathname.endsWith(
          fieldPath(populatedModelStudio.id, entityName, fieldName),
        ),
      );

      await editDialog.locator('.save-button').click();

      const updateResponse = await updateResponsePromise;
      expect(updateResponse.status()).toBe(500);
    } finally {
      await page.unroute(updatePath);
    }

    await page.reload();

    const { editDialog: reloadedDialog } = await openExistingField(
      page,
      entityName,
      fieldName,
    );

    await expect(reloadedDialog.locator('#minimum-length')).toHaveValue('8');
    await expect(reloadedDialog.locator('#maximum-length')).toHaveValue('40');

    const specificationAfter = await getCanonicalSpecification(
      page,
      populatedModelStudio.id,
    );

    expect(specificationAfter).toEqual(specificationBefore);
  });
});
