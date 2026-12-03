import { test, expect } from './model-studio.fixtures';
import type { Page, Locator } from '@playwright/test';

const ENTITY = 'Order';
const ORIGINAL_IDENTITY = ['ORDER_ID'];
const UPDATED_IDENTITY = ['ORDER_NUMBER'];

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

test.describe('MS09 - Entity identity and primary keys', () => {
  test.describe.configure({ timeout: 120_000 });

  test(
    'MS09-01: Existing entity identity is displayed when opening the dialog',
    async ({ page, populatedModelStudio }) => {
      const inspector = await openEntityKeys(page, ENTITY);

      await expect(
        inspector.getByText('ORDER_ID', { exact: true }),
      ).toBeVisible();

      const dialog = await openIdentityDialog(page, inspector);

      await expect(dialog.locator('.field-option')).toHaveCount(3);

      await expect(
        dialog.locator('.field-option')
          .filter({ hasText: 'ORDER_ID' }),
      ).toHaveClass(/field-option--selected/);

      await expectSelectedIdentity(dialog, ORIGINAL_IDENTITY);

      await expect(
        dialog.locator('button.save-button'),
      ).toBeEnabled();

      await dialog.getByRole('button', {
        name: 'Cancel',
        exact: true,
      }).click();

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
    'MS09-02: Selecting another identity field and cancelling preserves the original identity',
    async ({ page, populatedModelStudio }) => {
      const inspector = await openEntityKeys(page, ENTITY);
      const dialog = await openIdentityDialog(page, inspector);

      await selectIdentityField(dialog, 'ORDER_ID');
      await selectIdentityField(dialog, 'ORDER_NUMBER');

      await expectSelectedIdentity(dialog, UPDATED_IDENTITY);

      await expect(
        dialog.locator('.field-option')
          .filter({ hasText: 'ORDER_NUMBER' }),
      ).toHaveClass(/field-option--selected/);

      await dialog.getByRole('button', {
        name: 'Cancel',
        exact: true,
      }).click();

      await expect(dialog).toBeHidden();

      const persisted = await getPersistedEntity(
        page,
        populatedModelStudio.id,
        ENTITY,
      );

      expect(persisted.identity?.fields).toEqual(ORIGINAL_IDENTITY);

      await expect(
        inspector.locator('app-inspector-keys')
          .getByText('ORDER_ID', { exact: true }),
      ).toBeVisible();

      await expect(
        inspector.locator('app-inspector-keys')
          .getByText('ORDER_NUMBER', { exact: true }),
      ).toHaveCount(0);
    },
  );

  test(
    'MS09-03: Saving an updated identity persists the API and specification state',
    async ({ page, populatedModelStudio }) => {
      const inspector = await openEntityKeys(page, ENTITY);
      const dialog = await openIdentityDialog(page, inspector);

      await selectIdentityField(dialog, 'ORDER_ID');
      await selectIdentityField(dialog, 'ORDER_NUMBER');

      await expectSelectedIdentity(dialog, UPDATED_IDENTITY);

      const identityPath =
        `/api/v1/data-models/${populatedModelStudio.id}` +
        `/specification/entities/${encodeURIComponent(ENTITY)}/identity`;

      const responsePromise = page.waitForResponse((response) =>
        response.request().method() === 'PUT' &&
        new URL(response.url()).pathname === identityPath,
      );

      await dialog.locator('button.save-button').click();

      const response = await responsePromise;

      expect(response.status()).toBe(200);

      const responseEntity = await response.json() as {
        name: string;
        identity?: {
          fields?: string[];
        };
      };

      expect(responseEntity.name).toBe(ENTITY);
      expect(responseEntity.identity?.fields).toEqual(UPDATED_IDENTITY);

      await expect(dialog).toBeHidden();

      const persisted = await getPersistedEntity(
        page,
        populatedModelStudio.id,
        ENTITY,
      );

      expect(persisted.identity?.fields).toEqual(UPDATED_IDENTITY);

      await page.reload();

      const reloadedInspector = await openEntityKeys(page, ENTITY);

      await expect(
        reloadedInspector.locator('app-inspector-keys')
          .getByText('ORDER_NUMBER', { exact: true }),
      ).toBeVisible();

      await expect(
        reloadedInspector.locator('app-inspector-keys')
          .getByText('ORDER_ID', { exact: true }),
      ).toHaveCount(0);

      const persistedAfterReload = await getPersistedEntity(
        page,
        populatedModelStudio.id,
        ENTITY,
      );

      expect(persistedAfterReload.identity?.fields)
        .toEqual(UPDATED_IDENTITY);
    },
  );

  test('MS09-04: Empty identity selection cannot be saved', async ({
    populatedModelStudio,
    page,
  }) => {
    const inspector = await openEntityKeys(page, ENTITY);

    const dialog = await openIdentityDialog(page, inspector);

    // Remove the existing identity field.
    await dialog.locator('.field-option').filter({
      hasText: 'ORDER_ID',
    }).click();

    // Confirm that no identity field remains selected.
    await expect(
      dialog.locator('.selected-fields .field-chip')
    ).toHaveCount(0);

    // Saving an empty identity must be disabled.
    await expect(
      dialog.locator('button.save-button')
    ).toBeDisabled();

    // Cancel and verify that the persisted identity is unchanged.
    await dialog.locator('button.cancel-button').click();

    const persistedEntity = await getPersistedEntity(
      page,
      populatedModelStudio.id,
      ENTITY,
    );

    expect(persistedEntity.identity.fields).toEqual(ORIGINAL_IDENTITY);
  });

});
