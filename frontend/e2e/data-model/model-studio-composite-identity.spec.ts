import { test, expect } from './model-studio.fixtures';
import type { Page, Locator } from '@playwright/test';

const ENTITY = 'Order';
const ORIGINAL_IDENTITY = ['ORDER_ID'];
const COMPOSITE_IDENTITY = ['ORDER_ID', 'ORDER_NUMBER'];
const UPDATED_COMPOSITE_IDENTITY = ['ORDER_ID', 'CUSTOMER_ID'];
const NEW_COMPOSITE_IDENTITY = ['CUSTOMER_ID', 'ORDER_NUMBER'];

async function openEntityKeys(
  page: Page,
  entityName: string,
): Promise<Locator> {
  const entityNode = page.locator('app-model-studio-entity-node')
    .filter({ hasText: entityName });

  await expect(entityNode).toHaveCount(1);
  await entityNode.click();

  const inspector = page.locator('app-model-studio-entity-inspector');

  await inspector.getByRole('button', {
    name: 'Keys',
    exact: true,
  }).click();

  await expect(inspector.locator('app-inspector-keys')).toBeVisible();

  return inspector;
}

async function openIdentityDialog(
  page: Page,
  inspector: Locator,
): Promise<Locator> {
  await inspector.getByRole('button', {
    name: /Edit Identity/,
  }).click();

  const dialog = page.getByRole('dialog', {
    name: 'Edit Entity Identity',
    exact: true,
  });

  await expect(dialog).toBeVisible();

  return dialog;
}

async function getAuthorizationHeaders(
  page: Page,
): Promise<Record<string, string>> {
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

async function getPersistedEntity(
  page: Page,
  modelId: string,
  entityName: string,
) {
  const origin = new URL(page.url()).origin;

  const response = await page.context().request.get(
    `${origin}/api/v1/data-models/${modelId}/specification`,
    {
      headers: await getAuthorizationHeaders(page),
    },
  );

  expect(response.status()).toBe(200);

  const specification = await response.json() as {
    entities: Array<{
      name: string;
      identity?: {
        fields?: string[];
      };
    }>;
  };

  const entity = specification.entities.find(
    (item) => item.name === entityName,
  );

  expect(entity, `${entityName} should exist in the persisted specification`)
    .toBeTruthy();

  return entity!;
}

async function selectIdentityField(
  dialog: Locator,
  fieldName: string,
): Promise<void> {
  const fieldOption = dialog.locator('.field-option')
    .filter({ hasText: fieldName });

  await expect(fieldOption).toHaveCount(1);
  await fieldOption.click();
}

async function expectSelectedIdentity(
  dialog: Locator,
  fields: string[],
): Promise<void> {
  const chips = dialog.locator('.selected-fields .field-chip');

  await expect(chips).toHaveCount(fields.length);

  for (let index = 0; index < fields.length; index += 1) {
    await expect(chips.nth(index)).toHaveText(fields[index]);
  }
}

async function saveIdentity(
  page: Page,
  dialog: Locator,
  modelId: string,
): Promise<any> {
  const identityPath =
    `/api/v1/data-models/${modelId}` +
    `/specification/entities/${encodeURIComponent(ENTITY)}/identity`;

  const responsePromise = page.waitForResponse((response) =>
    response.request().method() === 'PUT' &&
    new URL(response.url()).pathname === identityPath,
  );

  await dialog.locator('button.save-button').click();

  const response = await responsePromise;
  expect(response.status()).toBe(200);

  await expect(dialog).toBeHidden();

  return response.json();
}

test.describe('MS10 - Composite identity keys', () => {
  test.describe.configure({ timeout: 120_000 });

  test(
    'MS10-01: Existing composite identity is displayed with all components selected in order',
    async ({ page, compositeIdentityModelStudio }) => {
      const inspector = await openEntityKeys(page, ENTITY);

      const dialog = await openIdentityDialog(page, inspector);

      await expect(dialog.locator('.field-option')).toHaveCount(3);
      await expectSelectedIdentity(dialog, COMPOSITE_IDENTITY);

      for (const field of COMPOSITE_IDENTITY) {
        await expect(
          dialog.locator('.field-option').filter({ hasText: field }),
        ).toHaveClass(/field-option--selected/);
      }

      const persisted = await getPersistedEntity(
        page,
        compositeIdentityModelStudio.id,
        ENTITY,
      );

      expect(persisted.identity?.fields).toEqual(COMPOSITE_IDENTITY);

      await dialog.locator('button.cancel-button').click();
      await expect(dialog).toBeHidden();
    },
  );

  test(
    'MS10-02: Selecting multiple identity fields preserves their selection order',
    async ({ page, populatedModelStudio }) => {
      const inspector = await openEntityKeys(page, ENTITY);
      const dialog = await openIdentityDialog(page, inspector);

      await selectIdentityField(dialog, 'ORDER_ID');
      await selectIdentityField(dialog, 'CUSTOMER_ID');
      await selectIdentityField(dialog, 'ORDER_NUMBER');

      await expectSelectedIdentity(dialog, NEW_COMPOSITE_IDENTITY);

      await dialog.locator('button.cancel-button').click();
      await expect(dialog).toBeHidden();

      const persisted = await getPersistedEntity(
        page,
        populatedModelStudio.id,
        ENTITY,
      );

      expect(persisted.identity?.fields).toEqual(ORIGINAL_IDENTITY);
    },
  );

  test(
    'MS10-03: Saving a new composite identity persists all components in order',
    async ({ page, populatedModelStudio }) => {
      const inspector = await openEntityKeys(page, ENTITY);
      const dialog = await openIdentityDialog(page, inspector);

      await selectIdentityField(dialog, 'ORDER_ID');
      await selectIdentityField(dialog, 'CUSTOMER_ID');
      await selectIdentityField(dialog, 'ORDER_NUMBER');

      await expectSelectedIdentity(dialog, NEW_COMPOSITE_IDENTITY);

      const responseEntity = await saveIdentity(
        page,
        dialog,
        populatedModelStudio.id,
      );

      expect(responseEntity.name).toBe(ENTITY);
      expect(responseEntity.identity?.fields).toEqual(NEW_COMPOSITE_IDENTITY);

      const persisted = await getPersistedEntity(
        page,
        populatedModelStudio.id,
        ENTITY,
      );

      expect(persisted.identity?.fields).toEqual(NEW_COMPOSITE_IDENTITY);
    },
  );

  test(
    'MS10-04: Editing an existing composite identity persists the updated components',
    async ({ page, compositeIdentityModelStudio }) => {
      const inspector = await openEntityKeys(page, ENTITY);
      const dialog = await openIdentityDialog(page, inspector);

      await expectSelectedIdentity(dialog, COMPOSITE_IDENTITY);

      await selectIdentityField(dialog, 'ORDER_NUMBER');
      await selectIdentityField(dialog, 'CUSTOMER_ID');

      await expectSelectedIdentity(dialog, UPDATED_COMPOSITE_IDENTITY);

      const responseEntity = await saveIdentity(
        page,
        dialog,
        compositeIdentityModelStudio.id,
      );

      expect(responseEntity.identity?.fields)
        .toEqual(UPDATED_COMPOSITE_IDENTITY);

      const persisted = await getPersistedEntity(
        page,
        compositeIdentityModelStudio.id,
        ENTITY,
      );

      expect(persisted.identity?.fields)
        .toEqual(UPDATED_COMPOSITE_IDENTITY);
    },
  );

  test(
    'MS10-05: Cancelling a composite identity edit preserves the original key',
    async ({ page, compositeIdentityModelStudio }) => {
      const inspector = await openEntityKeys(page, ENTITY);
      const dialog = await openIdentityDialog(page, inspector);

      await expectSelectedIdentity(dialog, COMPOSITE_IDENTITY);

      await selectIdentityField(dialog, 'ORDER_NUMBER');
      await selectIdentityField(dialog, 'CUSTOMER_ID');

      await expectSelectedIdentity(dialog, UPDATED_COMPOSITE_IDENTITY);

      await dialog.locator('button.cancel-button').click();
      await expect(dialog).toBeHidden();

      const persisted = await getPersistedEntity(
        page,
        compositeIdentityModelStudio.id,
        ENTITY,
      );

      expect(persisted.identity?.fields).toEqual(COMPOSITE_IDENTITY);

      await expect(
        inspector.locator('app-inspector-keys')
          .getByText('ORDER_ID', { exact: true }),
      ).toBeVisible();

      await expect(
        inspector.locator('app-inspector-keys')
          .getByText('ORDER_NUMBER', { exact: true }),
      ).toBeVisible();
    },
  );

  test(
    'MS10-06: Composite identity component ordering survives page reload',
    async ({ page, populatedModelStudio }) => {
      const inspector = await openEntityKeys(page, ENTITY);
      const dialog = await openIdentityDialog(page, inspector);

      await selectIdentityField(dialog, 'ORDER_ID');
      await selectIdentityField(dialog, 'CUSTOMER_ID');
      await selectIdentityField(dialog, 'ORDER_NUMBER');

      await expectSelectedIdentity(dialog, NEW_COMPOSITE_IDENTITY);

      await saveIdentity(page, dialog, populatedModelStudio.id);

      await page.reload();

      const reloadedInspector = await openEntityKeys(page, ENTITY);
      const reloadedDialog = await openIdentityDialog(page, reloadedInspector);

      await expectSelectedIdentity(reloadedDialog, NEW_COMPOSITE_IDENTITY);

      const persisted = await getPersistedEntity(
        page,
        populatedModelStudio.id,
        ENTITY,
      );

      expect(persisted.identity?.fields).toEqual(NEW_COMPOSITE_IDENTITY);

      await reloadedDialog.locator('button.cancel-button').click();
    },
  );
});
