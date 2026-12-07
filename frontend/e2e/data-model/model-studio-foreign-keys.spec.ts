import { test, expect } from './model-studio.fixtures';
import type { Page, Locator } from '@playwright/test';

test.describe.configure({ timeout: 120_000 });

async function openEntityForeignKeys(
  page: Page,
  entityName: string,
): Promise<Locator> {
  const entityNode = page
    .locator('app-model-studio-entity-node')
    .filter({ hasText: entityName });

  await expect(entityNode).toHaveCount(1);
  await entityNode.click();

  const inspector = page.locator('app-model-studio-entity-inspector');

  await inspector.getByRole('button', {
    name: 'Foreign Keys',
    exact: true,
  }).click();

  await expect(inspector.locator('app-inspector-foreign-keys')).toBeVisible();

  return inspector;
}

async function openAddForeignKeyDialog(
  page: Page,
  inspector: Locator,
): Promise<Locator> {
  const foreignKeyInspector = page.locator('app-inspector-foreign-keys');
  await expect(foreignKeyInspector).toBeVisible();

  const addButton = foreignKeyInspector.locator(
    'button.empty-action, button.inspector-action',
  );

  await expect(addButton).toHaveCount(1);
  await addButton.click();

  const dialog = page.getByRole('dialog', {
    name: 'Add Foreign Key',
    exact: true,
  });

  await expect(dialog).toBeVisible();
  return dialog;
}


async function openEditForeignKeyDialog(
  page: Page,
  inspector: Locator,
): Promise<Locator> {
  const foreignKeyRow = inspector.locator(
    'app-inspector-foreign-keys app-inspector-row',
  );

  await expect(foreignKeyRow).toHaveCount(1);
  await foreignKeyRow.locator('button.inspector-row-edit').click();

  const dialog = page.getByRole('dialog', {
    name: 'Edit Foreign Key',
    exact: true,
  });

  await expect(dialog).toBeVisible();
  return dialog;
}



async function openEntityRelationships(
  page: Page,
  entityName: string,
): Promise<Locator> {
  const inspector = await openEntityForeignKeys(page, entityName);

  await inspector.getByRole('button', {
    name: /Relationships/,
  }).click();

  await expect(
    inspector.locator('app-inspector-relationships'),
  ).toBeVisible();

  return inspector;
}

async function openAddRelationshipDialog(
  page: Page,
  inspector: Locator,
): Promise<Locator> {
  const relationshipInspector = inspector.locator(
    'app-inspector-relationships',
  );

  await expect(relationshipInspector).toBeVisible();

  const addButton = relationshipInspector.locator(
    'button.empty-action, button.inspector-action',
  );

  await expect(addButton).toHaveCount(1);
  await addButton.click();

  const dialog = page.getByRole('dialog', {
    name: 'Add Relationship',
    exact: true,
  });

  await expect(dialog).toBeVisible();
  return dialog;
}

async function openEditRelationshipDialog(
  page: Page,
  inspector: Locator,
): Promise<Locator> {
  const relationshipInspector = inspector.locator(
    'app-inspector-relationships',
  );

  const relationshipRow = relationshipInspector.locator(
    'app-inspector-row',
  );

  await expect(relationshipRow).toHaveCount(1);
  await relationshipRow.locator('button.inspector-row-edit').click();

  const dialog = page.getByRole('dialog', {
    name: 'Edit Relationship',
    exact: true,
  });

  await expect(dialog).toBeVisible();
  return dialog;
}

async function createRelationshipDialog(
  page: Page,
  inspector: Locator,
  targetEntity = 'Order',
): Promise<Locator> {
  const dialog = await openAddRelationshipDialog(page, inspector);

  await dialog.locator('select').selectOption(targetEntity);

  await expect(dialog.locator('.foreign-key-card')).toBeVisible();
  return dialog;
}

async function setRelationshipParticipation(
  dialog: Locator,
  source: 'MANDATORY' | 'OPTIONAL',
  target: 'MANDATORY' | 'OPTIONAL',
): Promise<void> {
  const cards = dialog.locator('.participation-card');

  await expect(cards).toHaveCount(2);

  await cards.nth(0).getByRole('button', {
    name: source === 'MANDATORY' ? 'Every record' : 'Some records',
    exact: true,
  }).click();

  await cards.nth(1).getByRole('button', {
    name: target === 'MANDATORY' ? 'Every record' : 'Some records',
    exact: true,
  }).click();
}

async function expectRelationshipParticipation(
  dialog: Locator,
  source: 'MANDATORY' | 'OPTIONAL',
  target: 'MANDATORY' | 'OPTIONAL',
): Promise<void> {
  const cards = dialog.locator('.participation-card');

  await expect(cards).toHaveCount(2);

  await expect(
    cards.nth(0).getByRole('button', {
      name: source === 'MANDATORY' ? 'Every record' : 'Some records',
      exact: true,
    }),
  ).toHaveClass(/active/);

  await expect(
    cards.nth(1).getByRole('button', {
      name: target === 'MANDATORY' ? 'Every record' : 'Some records',
      exact: true,
    }),
  ).toHaveClass(/active/);
}

async function saveAndReopenRelationship(
  page: Page,
  inspector: Locator,
  dialog: Locator,
  sourceEntity = 'Customer',
): Promise<Locator> {
  await dialog.locator('button.save-button').click();
  await expect(dialog).toBeHidden();

  const refreshedInspector = await openEntityRelationships(
    page,
    sourceEntity,
  );

  return openEditRelationshipDialog(page, refreshedInspector);
}

test.describe('MS11 - Single-field foreign keys', () => {
  test('MS11-01: Opening Add Foreign Key displays the dialog', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await expect(dialog.getByText('Define the foreign key')).toBeVisible();
    await expect(dialog.locator('button.save-button')).toBeVisible();
    await expect(dialog.locator('button.save-button')).toContainText(
      'Save Foreign Key',
    );
  });

  test('MS11-02: Source entity is correctly identified from the selected entity', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    const sourceEntity = dialog.locator('.contextual-entity').first();

    await expect(sourceEntity).toContainText('Order');
  });

  test('MS11-03: Selecting a target entity identifies its identity', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    const targetSelect = dialog.locator('select');

    await expect(targetSelect).toHaveCount(1);
    await targetSelect.selectOption('Customer');

    await expect(dialog.locator('.foreign-key-card')).toContainText(
      'Customer identity',
    );
    await expect(dialog.locator('.foreign-key-card')).toContainText(
      'CUSTOMER_ID',
    );
  });

  test('MS11-04: Selecting the source entity as target is prevented', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    const targetSelect = dialog.locator('select');
    const selfReferenceOption = targetSelect.locator('option[value="Order"]');

    await expect(selfReferenceOption).toBeDisabled();
  });

  test('MS11-05: A target without identity cannot be saved', async ({
    page,
    foreignKeyNoIdentityModelStudio,
  }) => {
    const specificationPath =
      `/data-models/${encodeURIComponent(foreignKeyNoIdentityModelStudio.id)}/specification`;

    const escapedSpecificationPath = specificationPath.replace(
      /[.*+?^${}()|[\]\\]/g,
      '\\$&',
    );

    const specificationRoute = new RegExp(
      `${escapedSpecificationPath}(?:\\?.*)?$`,
    );

    let specificationIntercepted = false;

    await page.route(specificationRoute, async (route) => {
      const response = await route.fetch();

      expect(response.ok()).toBeTruthy();

      const specification = await response.json() as {
        entities: Array<{
          name: string;
          identity?: {
            fields: string[];
          };
        }>;
      };

      const supplier = specification.entities.find(
        (entity) => entity.name === 'Supplier',
      );

      expect(supplier, 'Supplier should exist in the specification')
        .toBeTruthy();

      // Simulate a target entity returned without an identity.
      delete supplier!.identity;

      specificationIntercepted = true;

      await route.fulfill({
        response,
        json: specification,
      });
    });

    // Wait for the intercepted specification response before proceeding.
    const specificationResponsePromise = page.waitForResponse(
      (response) =>
        new URL(response.url()).pathname.endsWith(specificationPath) &&
        response.request().method() === 'GET',
    );

    await page.reload();
    await specificationResponsePromise;

    expect(
      specificationIntercepted,
      'The specification GET response should have been intercepted',
    ).toBe(true);

    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Supplier');

    await expect(dialog.getByText('Target identity required', {
      exact: true,
    })).toBeVisible();

    await expect(
      dialog.locator('button.save-button'),
    ).toBeDisabled();
  });

  test('MS11-06: Matching source and target fields are resolved automatically', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Customer');

    await expect(dialog.locator('.mapping-row')).toHaveCount(1);
    await expect(dialog.locator('.mapping-row').first()).toContainText(
      'CUSTOMER_ID',
    );

    await expect(dialog.getByText(
      'Automatically matched by field name',
      { exact: true },
    )).toBeVisible();
  });

  test('MS11-07: Missing source field prevents foreign key creation', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Customer');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Order');

    await expect(dialog.getByText('Source field required', {
      exact: true,
    })).toBeVisible();

    await expect(dialog.locator('button.save-button')).toBeDisabled();
  });

  test('MS11-08: Create a valid foreign key', async ({
    page,
    foreignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Customer');
    await expect(dialog.locator('button.save-button')).toBeEnabled();

    await dialog.locator('button.save-button').click();
    await expect(dialog).toBeHidden();

    const row = inspector.locator(
      'app-inspector-foreign-keys app-inspector-row',
    );

    await expect(row).toHaveCount(1);
    await expect(row).toContainText('Order.CUSTOMER_ID');
    await expect(row).toContainText('Customer.CUSTOMER_ID');
  });

  test('MS11-09: Duplicate foreign key creation is rejected', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Customer');

    const duplicateMessage = dialog.locator('.validation-card').filter({
      hasText: 'This foreign key already exists.',
    });

    await expect(duplicateMessage.first()).toBeVisible();

    await expect(dialog.locator('button.save-button')).toBeDisabled();
  });

  test('MS11-10: Edit an existing foreign key and preserve its mapping', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openEditForeignKeyDialog(page, inspector);

    const entities = dialog.locator('.contextual-entity');

    await expect(entities).toHaveCount(2);
    await expect(entities.nth(0)).toContainText('Order');
    await expect(entities.nth(1)).toContainText('Customer');

    await expect(dialog.locator('.mapping-row')).toHaveCount(1);
    await expect(dialog.locator('.mapping-row').first())
      .toContainText('CUSTOMER_ID');

    await dialog.locator('button.save-button').click();
    await expect(dialog).toBeHidden();

    const row = inspector.locator(
      'app-inspector-foreign-keys app-inspector-row',
    );

    await expect(row).toHaveCount(1);
    await expect(row).toContainText('Order.CUSTOMER_ID');
    await expect(row).toContainText('Customer.CUSTOMER_ID');
  });

  test('MS11-11: Cancel edit preserves the original foreign key', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openEditForeignKeyDialog(page, inspector);

    await expect(dialog.locator('.mapping-row')).toHaveCount(1);
    await dialog.locator('button.cancel-button').click();

    await expect(dialog).toBeHidden();

    const row = inspector.locator(
      'app-inspector-foreign-keys app-inspector-row',
    );

    await expect(row).toHaveCount(1);
    await expect(row).toContainText('Order.CUSTOMER_ID');
    await expect(row).toContainText('Customer.CUSTOMER_ID');
  });

  test('MS11-12: Delete a foreign key without a relationship dependency', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openEditForeignKeyDialog(page, inspector);

    await dialog.locator('button.delete-foreign-key-button').click();

    const confirmation = page.getByRole('dialog', {
      name: 'Delete this Foreign Key?',
      exact: true,
    });

    await expect(confirmation).toBeVisible();
    await confirmation.locator('button.confirm-button').click();

    await expect(confirmation).toBeHidden();
    await expect(dialog).toBeHidden();

    await expect(
      inspector.locator('app-inspector-foreign-keys app-inspector-row'),
    ).toHaveCount(0);

    await expect(
      inspector.getByText('No foreign keys yet', { exact: true }),
    ).toBeVisible();
  });

  test('MS11-13: Deletion is blocked by a dependent relationship', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openEditForeignKeyDialog(page, inspector);

    await dialog.locator('button.delete-foreign-key-button').click();

    const confirmation = page.getByRole('dialog', {
      name: 'Delete this Foreign Key?',
      exact: true,
    });

    await expect(confirmation).toBeVisible();
    await confirmation.locator('button.confirm-button').click();

    await expect(
      page.locator('app-confirmation-dialog [role="alert"]'),
    ).toBeVisible();

    await expect(confirmation).toBeVisible();
    await expect(dialog).toBeVisible();

    const row = inspector.locator(
      'app-inspector-foreign-keys app-inspector-row',
    );

    await expect(row).toHaveCount(1);
    await expect(row).toContainText('Order.CUSTOMER_ID');
    await expect(row).toContainText('Customer.CUSTOMER_ID');
  });

  test('MS11-14: Foreign key remains persisted after reloading Model Studio', async ({
    page,
    foreignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Customer');
    await expect(dialog.locator('button.save-button')).toBeEnabled();

    await dialog.locator('button.save-button').click();
    await expect(dialog).toBeHidden();

    await expect(
      inspector.locator('app-inspector-foreign-keys app-inspector-row'),
    ).toHaveCount(1);

    await page.reload();

    await expect(
      page.getByRole('heading', {
        name: 'Model Studio',
        exact: true,
      }),
    ).toBeVisible();

    const reloadedInspector = await openEntityForeignKeys(page, 'Order');
    const persistedRow = reloadedInspector.locator(
      'app-inspector-foreign-keys app-inspector-row',
    );

    await expect(persistedRow).toHaveCount(1);
    await expect(persistedRow).toContainText('Order.CUSTOMER_ID');
    await expect(persistedRow).toContainText('Customer.CUSTOMER_ID');
  });

});


test.describe('MS12 - Composite foreign keys', () => {
  test('MS12-01: Add Foreign Key dialog exposes source and target entities', async ({
    page,
    compositeForeignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await expect(dialog.locator('.contextual-entity').first())
      .toContainText('Order');

    const targetSelect = dialog.locator('select');
    await expect(targetSelect.locator('option[value="Customer"]')).toHaveCount(1);
    await expect(targetSelect.locator('option[value="Supplier"]')).toHaveCount(1);
    await expect(targetSelect.locator('option[value="Vendor"]')).toHaveCount(1);
  });

  test('MS12-02: Selecting the source entity as target is prevented', async ({
    page,
    compositeForeignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await expect(
      dialog.locator('select option[value="Order"]'),
    ).toBeDisabled();
  });

  test('MS12-03: Opening from an entity context preselects the source', async ({
    page,
    compositeForeignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await expect(dialog.locator('.contextual-entity').first())
      .toContainText('Order');
  });

  test('MS12-04: Composite target identity requirements are reflected in the mapping', async ({
    page,
    compositeForeignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Customer');

    await expect(dialog.locator('.foreign-key-card'))
      .toContainText('Customer identity');
    await expect(dialog.locator('.foreign-key-card'))
      .toContainText('TENANT_ID + ORGANIZATION_ID');
    await expect(dialog.locator('.mapping-row')).toHaveCount(2);
  });

  test('MS12-05: A target without identity cannot be saved', async ({
    page,
    compositeForeignKeyNoIdentityModelStudio,
  }) => {
    const specificationPath =
      `/data-models/${encodeURIComponent(compositeForeignKeyNoIdentityModelStudio.id)}/specification`;

    const escapedPath = specificationPath.replace(
      /[.*+?^${}()|[\]\\]/g,
      '\\$&',
    );

    let intercepted = false;

    await page.route(
      new RegExp(`${escapedPath}(?:\\?.*)?$`),
      async (route) => {
        const response = await route.fetch();
        expect(response.ok()).toBeTruthy();

        const specification = await response.json() as {
          entities: Array<{
            name: string;
            identity?: { fields: string[] };
          }>;
        };

        const vendor = specification.entities.find(
          (entity) => entity.name === 'Vendor',
        );

        expect(vendor, 'Vendor should exist').toBeTruthy();
        delete vendor!.identity;
        intercepted = true;

        await route.fulfill({ response, json: specification });
      },
    );

    const specificationResponsePromise = page.waitForResponse(
      (response) =>
        new URL(response.url()).pathname.endsWith(specificationPath) &&
        response.request().method() === 'GET',
    );

    await page.reload();
    await specificationResponsePromise;
    expect(intercepted).toBe(true);

    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Vendor');

    await expect(dialog.getByText('Target identity required', {
      exact: true,
    })).toBeVisible();

    await expect(dialog.locator('button.save-button')).toBeDisabled();
  });

  test('MS12-06: A single-field target identity produces a single-field mapping', async ({
    page,
    compositeForeignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Supplier');

    await expect(dialog.locator('.mapping-row')).toHaveCount(1);
    await expect(dialog.locator('.mapping-row').first())
      .toContainText('SUPPLIER_ID');
    await expect(dialog.locator('button.save-button')).toBeEnabled();
  });

  test('MS12-07: Composite target identity maps every component in identity order', async ({
    page,
    compositeForeignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Customer');

    const rows = dialog.locator('.mapping-row');
    await expect(rows).toHaveCount(2);

    await expect(rows.nth(0).locator('.mapping-field.source'))
      .toContainText('TENANT_ID');
    await expect(rows.nth(0).locator('.mapping-field.target'))
      .toContainText('TENANT_ID');

    await expect(rows.nth(1).locator('.mapping-field.source'))
      .toContainText('ORGANIZATION_ID');
    await expect(rows.nth(1).locator('.mapping-field.target'))
      .toContainText('ORGANIZATION_ID');

    await expect(dialog.locator('button.save-button')).toBeEnabled();
  });

  test('MS12-08: Missing composite source field prevents foreign key creation', async ({
    page,
    compositeForeignKeyCreateModelStudio,
  }) => {
    const specificationPath =
      `/data-models/${encodeURIComponent(compositeForeignKeyCreateModelStudio.id)}/specification`;

    const escapedPath = specificationPath.replace(
      /[.*+?^${}()|[\]\\]/g,
      '\\$&',
    );

    let intercepted = false;

    await page.route(
      new RegExp(`${escapedPath}(?:\\?.*)?$`),
      async (route) => {
        const response = await route.fetch();
        expect(response.ok()).toBeTruthy();

        const specification = await response.json() as {
          entities: Array<{
            name: string;
            fields: Array<{ name: string }>;
          }>;
        };

        const order = specification.entities.find(
          (entity) => entity.name === 'Order',
        );

        expect(order, 'Order should exist').toBeTruthy();

        order!.fields = order!.fields.filter(
          (field) => field.name !== 'ORGANIZATION_ID',
        );

        intercepted = true;
        await route.fulfill({ response, json: specification });
      },
    );

    const specificationResponsePromise = page.waitForResponse(
      (response) =>
        new URL(response.url()).pathname.endsWith(specificationPath) &&
        response.request().method() === 'GET',
    );

    await page.reload();
    await specificationResponsePromise;
    expect(intercepted).toBe(true);

    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Customer');

    await expect(dialog.getByText('Source field required', {
      exact: true,
    })).toBeVisible();

    await expect(dialog.locator('button.save-button')).toBeDisabled();
  });

  test('MS12-09: Changing target entity recalculates the composite mapping', async ({
    page,
    compositeForeignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);
    const targetSelect = dialog.locator('select');

    await targetSelect.selectOption('Customer');
    await expect(dialog.locator('.mapping-row')).toHaveCount(2);
    await expect(dialog.locator('.mapping-row').first())
      .toContainText('TENANT_ID');

    await targetSelect.selectOption('Vendor');

    const rows = dialog.locator('.mapping-row');
    await expect(rows).toHaveCount(2);
    await expect(rows.nth(0)).toContainText('REGION_ID');
    await expect(rows.nth(1)).toContainText('VENDOR_ID');
    await expect(dialog.locator('button.save-button')).toBeEnabled();
  });

  test('MS12-10: Duplicate composite foreign key is rejected', async ({
    page,
    compositeForeignKeyModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Customer');

    await expect(
      dialog.locator('.validation-card').filter({
        hasText: 'This foreign key already exists.',
      }).first(),
    ).toBeVisible();

    await expect(dialog.locator('button.save-button')).toBeDisabled();
  });

  test('MS12-11: A valid composite foreign key is saved and persisted', async ({
    page,
    compositeForeignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openAddForeignKeyDialog(page, inspector);

    await dialog.locator('select').selectOption('Customer');
    await expect(dialog.locator('.mapping-row')).toHaveCount(2);
    await expect(dialog.locator('button.save-button')).toBeEnabled();

    await dialog.locator('button.save-button').click();
    await expect(dialog).toBeHidden();

    const row = inspector.locator(
      'app-inspector-foreign-keys app-inspector-row',
    );

    await expect(row).toHaveCount(1);
    await expect(row).toContainText('Order.TENANT_ID');
    await expect(row).toContainText('Order.ORGANIZATION_ID');
    await expect(row).toContainText('Customer.TENANT_ID');
    await expect(row).toContainText('Customer.ORGANIZATION_ID');

    await page.reload();

    const reloadedInspector = await openEntityForeignKeys(page, 'Order');
    const persistedRow = reloadedInspector.locator(
      'app-inspector-foreign-keys app-inspector-row',
    );

    await expect(persistedRow).toHaveCount(1);
    await expect(persistedRow).toContainText('Order.TENANT_ID');
    await expect(persistedRow).toContainText('Order.ORGANIZATION_ID');
    await expect(persistedRow).toContainText('Customer.TENANT_ID');
    await expect(persistedRow).toContainText('Customer.ORGANIZATION_ID');
  });

  test('MS12-12: Editing an existing composite foreign key keeps endpoints locked', async ({
    page,
    compositeForeignKeyModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openEditForeignKeyDialog(page, inspector);

    const entities = dialog.locator('.contextual-entity');
    await expect(entities).toHaveCount(2);
    await expect(entities.nth(0)).toContainText('Order');
    await expect(entities.nth(1)).toContainText('Customer');

    await expect(dialog.locator('select')).toHaveCount(0);
    await expect(dialog.locator('.mapping-row')).toHaveCount(2);
    await expect(dialog.locator('.mapping-row').nth(0))
      .toContainText('TENANT_ID');
    await expect(dialog.locator('.mapping-row').nth(1))
      .toContainText('ORGANIZATION_ID');
  });

  test('MS12-13: Cancelling composite foreign key edit preserves the original mapping', async ({
    page,
    compositeForeignKeyModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openEditForeignKeyDialog(page, inspector);

    await expect(dialog.locator('.mapping-row')).toHaveCount(2);
    await dialog.locator('button.cancel-button').click();
    await expect(dialog).toBeHidden();

    const row = inspector.locator(
      'app-inspector-foreign-keys app-inspector-row',
    );

    await expect(row).toHaveCount(1);
    await expect(row).toContainText('Order.TENANT_ID');
    await expect(row).toContainText('Order.ORGANIZATION_ID');
    await expect(row).toContainText('Customer.TENANT_ID');
    await expect(row).toContainText('Customer.ORGANIZATION_ID');
  });

  test('MS12-14: Cancelling composite foreign key deletion preserves it', async ({
    page,
    compositeForeignKeyModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openEditForeignKeyDialog(page, inspector);

    await dialog.locator('button.delete-foreign-key-button').click();

    const confirmation = page.getByRole('dialog', {
      name: 'Delete this Foreign Key?',
      exact: true,
    });

    await expect(confirmation).toBeVisible();
    await confirmation.locator('button.cancel-button').click();

    await expect(confirmation).toBeHidden();
    await expect(dialog).toBeVisible();

    const row = inspector.locator(
      'app-inspector-foreign-keys app-inspector-row',
    );

    await expect(row).toHaveCount(1);
    await expect(row).toContainText('Order.TENANT_ID');
    await expect(row).toContainText('Customer.ORGANIZATION_ID');
  });

  test('MS12-15: Deleting a composite foreign key used by a relationship is blocked', async ({
    page,
    compositeForeignKeyModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openEditForeignKeyDialog(page, inspector);

    await dialog.locator('button.delete-foreign-key-button').click();

    const confirmation = page.getByRole('dialog', {
      name: 'Delete this Foreign Key?',
      exact: true,
    });

    await expect(confirmation).toBeVisible();
    await confirmation.locator('button.confirm-button').click();

    await expect(
      page.locator('app-confirmation-dialog [role="alert"]'),
    ).toBeVisible();

    await expect(confirmation).toBeVisible();
    await expect(dialog).toBeVisible();

    const row = inspector.locator(
      'app-inspector-foreign-keys app-inspector-row',
    );

    await expect(row).toHaveCount(1);
    await expect(row).toContainText('Order.TENANT_ID');
    await expect(row).toContainText('Customer.ORGANIZATION_ID');
  });

  test('MS12-16: Removing the relationship dependency allows composite foreign key deletion', async ({
    page,
    compositeForeignKeyModelStudio,
  }) => {
    const inspector = await openEntityForeignKeys(page, 'Order');

    await inspector.getByRole('button', { name: /Relationships/ }).click();

    const relationshipRow = inspector.locator(
      'app-inspector-relationships app-inspector-row',
    );

    await expect(relationshipRow).toHaveCount(1);
    await relationshipRow.locator('button.inspector-row-edit').click();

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
    await relationshipConfirmation.locator('button.confirm-button').click();

    await expect(relationshipDialog).toBeHidden();

    const refreshedInspector = await openEntityForeignKeys(page, 'Order');
    const foreignKeyDialog = await openEditForeignKeyDialog(
      page,
      refreshedInspector,
    );

    await foreignKeyDialog.locator(
      'button.delete-foreign-key-button',
    ).click();

    const foreignKeyConfirmation = page.getByRole('dialog', {
      name: 'Delete this Foreign Key?',
      exact: true,
    });

    await expect(foreignKeyConfirmation).toBeVisible();
    await foreignKeyConfirmation.locator('button.confirm-button').click();

    await expect(foreignKeyConfirmation).toBeHidden();
    await expect(foreignKeyDialog).toBeHidden();

    await expect(
      refreshedInspector.locator(
        'app-inspector-foreign-keys app-inspector-row',
      ),
    ).toHaveCount(0);
  });

  test('MS12-17: Composite foreign key deletion reports failure and succeeds on retry', async ({
    page,
    compositeForeignKeyNoDependencyModelStudio,
  }) => {
    const deletePath =
      new RegExp(
        `/data-models/${encodeURIComponent(compositeForeignKeyNoDependencyModelStudio.id)}/specification/foreign-keys(?:\\?.*)?$`,
      );

    let deleteAttempts = 0;

    await page.route(deletePath, async (route) => {
      if (route.request().method() !== 'DELETE') {
        await route.continue();
        return;
      }

      deleteAttempts += 1;

      if (deleteAttempts === 1) {
        await route.fulfill({
          status: 500,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: 'Simulated composite foreign key deletion failure.',
          }),
        });
        return;
      }

      await route.continue();
    });

    const inspector = await openEntityForeignKeys(page, 'Order');
    const dialog = await openEditForeignKeyDialog(page, inspector);

    await dialog.locator('button.delete-foreign-key-button').click();

    const confirmation = page.getByRole('dialog', {
      name: 'Delete this Foreign Key?',
      exact: true,
    });

    await expect(confirmation).toBeVisible();
    await confirmation.locator('button.confirm-button').click();

    await expect(
      page.locator('app-confirmation-dialog [role="alert"]'),
    ).toContainText('Simulated composite foreign key deletion failure.');

    await expect(confirmation).toBeVisible();
    await expect(dialog).toBeVisible();
    expect(deleteAttempts).toBe(1);

    await confirmation.locator('button.confirm-button').click();

    await expect(confirmation).toBeHidden();
    await expect(dialog).toBeHidden();

    await expect(
      inspector.locator(
        'app-inspector-foreign-keys app-inspector-row',
      ),
    ).toHaveCount(0);

    expect(deleteAttempts).toBe(2);
  });
});

test.describe('MS13 - Relationships', () => {
  test('MS13-01: Opening Add Relationship displays the relationship dialog', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openAddRelationshipDialog(page, inspector);

    await expect(dialog.getByText('Define the relationship')).toBeVisible();
    await expect(dialog.locator('.save-button')).toBeVisible();
    await expect(dialog.locator('.save-button')).toContainText(
      'Save Relationship',
    );
  });

  test('MS13-02: Selecting the same source and target entity is prevented', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openAddRelationshipDialog(page, inspector);

    const targetSelect = dialog.locator('select');
    const sourceEntity = dialog.locator('.contextual-entity').first();

    await expect(sourceEntity).toContainText('Customer');
    await expect(targetSelect).toHaveCount(1);
    await expect(
      targetSelect.locator('option[value="Customer"]'),
    ).toBeDisabled();
  });

  test('MS13-03: Opening from an entity context preselects the source entity', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openAddRelationshipDialog(page, inspector);

    await expect(
      dialog.locator('.contextual-entity').first(),
    ).toContainText('Customer');
  });

  test('MS13-04: Selecting valid endpoints resolves the relationship endpoints', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await createRelationshipDialog(page, inspector);

    await expect(dialog.locator('.contextual-entity').first())
      .toContainText('Customer');

    await expect(dialog.locator('select')).toHaveValue('Order');
    await expect(dialog.locator('.foreign-key-card')).toBeVisible();
  });

  test('MS13-05: Endpoints without a compatible foreign key cannot be saved', async ({
    page,
    foreignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openAddRelationshipDialog(page, inspector);

    await dialog.locator('select').selectOption('Order');

    await expect(dialog.locator('.foreign-key-warning')).toContainText(
      'No compatible foreign key exists between these entities.',
    );

    await expect(dialog.locator('.relationship-options')).toHaveCount(0);
    await expect(dialog.locator('.participation-section')).toHaveCount(0);
    await expect(dialog.locator('.save-button')).toBeDisabled();
  });

  test('MS13-06: Resolving an existing foreign key displays its field mapping', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await createRelationshipDialog(page, inspector);

    const foreignKeyCard = dialog.locator('.foreign-key-card');

    await expect(foreignKeyCard).toContainText('Order.CUSTOMER_ID');
    await expect(foreignKeyCard).toContainText('Customer.CUSTOMER_ID');
    await expect(foreignKeyCard).toContainText('Resolved');
  });

  test('MS13-07: Multiple compatible foreign keys produce an ambiguity warning', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    const specificationPath =
      `/data-models/${encodeURIComponent(foreignKeyNoDependencyModelStudio.id)}/specification`;

    const escapedSpecificationPath = specificationPath.replace(
      /[.*+?^${}()|[\]\\]/g,
      '\\$&',
    );

    const specificationRoute = new RegExp(
      `${escapedSpecificationPath}(?:\\?.*)?$`,
    );

    let specificationIntercepted = false;

    await page.route(specificationRoute, async (route) => {
      const response = await route.fetch();

      expect(response.ok()).toBeTruthy();

      const specification = await response.json() as {
        foreign_keys?: Array<Record<string, unknown>>;
      };

      const foreignKeys = specification.foreign_keys;

      expect(
        Array.isArray(foreignKeys),
        'Expected the specification to contain a foreign_keys array',
      ).toBe(true);

      expect(foreignKeys).toHaveLength(1);

      const secondForeignKey = JSON.parse(
        JSON.stringify(foreignKeys![0]),
      ) as Record<string, unknown>;

      secondForeignKey.name = 'FK_ORDER_CUSTOMER_SECOND';

      foreignKeys!.push(secondForeignKey);
      specificationIntercepted = true;

      await route.fulfill({
        response,
        json: specification,
      });
    });

    const specificationResponsePromise = page.waitForResponse(
      (response) =>
        new URL(response.url()).pathname.endsWith(specificationPath) &&
        response.request().method() === 'GET',
    );

    await page.reload();
    await specificationResponsePromise;

    expect(specificationIntercepted).toBe(true);

    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openAddRelationshipDialog(page, inspector);

    await dialog.locator('select').selectOption('Order');

    await expect(dialog.locator('.foreign-key-warning')).toContainText(
      'Multiple foreign keys exist between these entities.',
    );

    await expect(dialog.locator('.relationship-options')).toHaveCount(0);
    await expect(dialog.locator('.save-button')).toBeDisabled();
  });

  test('MS13-08: Relationship options remain unavailable without foreign key resolution', async ({
    page,
    foreignKeyCreateModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openAddRelationshipDialog(page, inspector);

    await dialog.locator('select').selectOption('Order');

    await expect(dialog.locator('.foreign-key-warning')).toContainText(
      'No compatible foreign key exists between these entities.',
    );

    await expect(dialog.locator('.relationship-options')).toHaveCount(0);
    await expect(dialog.locator('.participation-section')).toHaveCount(0);
    await expect(dialog.locator('.save-button')).toBeDisabled();

    await dialog.locator('.cancel-button').click();
    await expect(dialog).toBeHidden();
  });

  test('MS13-09: ONE_TO_ONE relationship type is saved correctly', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await createRelationshipDialog(page, inspector);

    await dialog.locator('.relationship-option').nth(0).click();
    await expect(dialog.locator('.relationship-option--selected')).toHaveCount(1);

    const editedDialog = await saveAndReopenRelationship(
      page,
      inspector,
      dialog,
    );

    await expect(
      editedDialog.locator('.relationship-option').nth(0),
    ).toHaveClass(/relationship-option--selected/);
  });

  test('MS13-10: ONE_TO_MANY relationship type is saved correctly', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await createRelationshipDialog(page, inspector);

    await dialog.locator('.relationship-option').nth(1).click();

    const editedDialog = await saveAndReopenRelationship(
      page,
      inspector,
      dialog,
    );

    await expect(
      editedDialog.locator('.relationship-option').nth(1),
    ).toHaveClass(/relationship-option--selected/);
  });

  test('MS13-11: MANY_TO_ONE relationship type is saved correctly', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    // Order is the FK child and Customer is the FK parent:
    // Order.CUSTOMER_ID -> Customer.CUSTOMER_ID.
    const inspector = await openEntityRelationships(page, 'Order');
    const dialog = await createRelationshipDialog(
      page,
      inspector,
      'Customer',
    );

    await dialog.locator('.relationship-option').nth(2).click();

    const editedDialog = await saveAndReopenRelationship(
      page,
      inspector,
      dialog,
      'Order',
    );

    await expect(
      editedDialog.locator('.relationship-option').nth(2),
    ).toHaveClass(/relationship-option--selected/);
  });

  test('MS13-12: Direct MANY_TO_MANY relationship is rejected as unsupported', async ({
    page,
    foreignKeyNoDependencyModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await createRelationshipDialog(page, inspector);

    await dialog.locator('.relationship-option').nth(3).click();

    const responsePromise = page.waitForResponse((response) => {
      return (
        response.url().includes('/specification/relationships') &&
        response.request().method() === 'POST'
      );
    });

    await dialog.locator('button.save-button').click();

    const response = await responsePromise;

    // The canonical validator must reject unsupported relationship mappings.
    expect(response.ok()).toBe(false);

    const responseBody = await response.json();

    expect(responseBody.detail.can_continue).toBe(false);
    expect(responseBody.detail.unsupported).toBe(1);

    const unsupportedFinding = responseBody.detail.findings.find(
      (finding: { title?: string }) =>
        finding.title === 'Unsupported Many To Many',
    );

    expect(unsupportedFinding).toBeDefined();
    expect(unsupportedFinding.severity).toBe('unsupported');
    expect(unsupportedFinding.category).toBe('Relationship');
    expect(unsupportedFinding.details).toContain(
      'Explicit junction or association evidence is required.',
    );

    // A rejected save must leave the authoring dialog open.
    await expect(dialog).toBeVisible();
  });

  test('MS13-13: Source participation can be changed and persisted', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openEditRelationshipDialog(page, inspector);

    await setRelationshipParticipation(dialog, 'OPTIONAL', 'OPTIONAL');

    const editedDialog = await saveAndReopenRelationship(
      page,
      inspector,
      dialog,
    );

    await expectRelationshipParticipation(
      editedDialog,
      'OPTIONAL',
      'OPTIONAL',
    );
  });

  test('MS13-14: Target participation can be changed and persisted', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openEditRelationshipDialog(page, inspector);

    await setRelationshipParticipation(dialog, 'MANDATORY', 'MANDATORY');

    const editedDialog = await saveAndReopenRelationship(
      page,
      inspector,
      dialog,
    );

    await expectRelationshipParticipation(
      editedDialog,
      'MANDATORY',
      'MANDATORY',
    );
  });

  test('MS13-15: MANDATORY / MANDATORY participation is persisted', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openEditRelationshipDialog(page, inspector);

    await setRelationshipParticipation(dialog, 'MANDATORY', 'MANDATORY');

    const editedDialog = await saveAndReopenRelationship(
      page,
      inspector,
      dialog,
    );

    await expectRelationshipParticipation(
      editedDialog,
      'MANDATORY',
      'MANDATORY',
    );
  });

  test('MS13-16: MANDATORY / OPTIONAL participation is persisted', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openEditRelationshipDialog(page, inspector);

    await setRelationshipParticipation(dialog, 'MANDATORY', 'OPTIONAL');

    const editedDialog = await saveAndReopenRelationship(
      page,
      inspector,
      dialog,
    );

    await expectRelationshipParticipation(
      editedDialog,
      'MANDATORY',
      'OPTIONAL',
    );
  });

  test('MS13-17: OPTIONAL / MANDATORY participation is persisted', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openEditRelationshipDialog(page, inspector);

    await setRelationshipParticipation(dialog, 'OPTIONAL', 'MANDATORY');

    const editedDialog = await saveAndReopenRelationship(
      page,
      inspector,
      dialog,
    );

    await expectRelationshipParticipation(
      editedDialog,
      'OPTIONAL',
      'MANDATORY',
    );
  });

  test('MS13-18: OPTIONAL / OPTIONAL participation is persisted', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openEditRelationshipDialog(page, inspector);

    await setRelationshipParticipation(dialog, 'OPTIONAL', 'OPTIONAL');

    const editedDialog = await saveAndReopenRelationship(
      page,
      inspector,
      dialog,
    );

    await expectRelationshipParticipation(
      editedDialog,
      'OPTIONAL',
      'OPTIONAL',
    );
  });

  test('MS13-19: Editing locks endpoints and allows type and participation updates', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openEditRelationshipDialog(page, inspector);

    const contextualEntities = dialog.locator('.contextual-entity');

    await expect(contextualEntities).toHaveCount(2);
    await expect(contextualEntities.nth(0)).toContainText('Customer');
    await expect(contextualEntities.nth(1)).toContainText('Order');

    await expect(
      contextualEntities.nth(0).locator('[title="Entity cannot be changed while editing"]'),
    ).toBeVisible();

    await expect(
      contextualEntities.nth(1).locator('[title="Entity cannot be changed while editing"]'),
    ).toBeVisible();

    await dialog.locator('.relationship-option').nth(0).click();
    await setRelationshipParticipation(dialog, 'OPTIONAL', 'MANDATORY');

    const editedDialog = await saveAndReopenRelationship(
      page,
      inspector,
      dialog,
    );

    await expect(
      editedDialog.locator('.relationship-option').nth(0),
    ).toHaveClass(/relationship-option--selected/);

    await expectRelationshipParticipation(
      editedDialog,
      'OPTIONAL',
      'MANDATORY',
    );
  });

  test('MS13-20: Cancelling deletion preserves the relationship and confirmation deletes it', async ({
    page,
    populatedModelStudio,
  }) => {
    const inspector = await openEntityRelationships(page, 'Customer');
    const dialog = await openEditRelationshipDialog(page, inspector);

    await dialog.locator('button.delete-relationship-button').click();

    const confirmation = page.getByRole('dialog', {
      name: 'Delete this Relationship?',
      exact: true,
    });

    await expect(confirmation).toBeVisible();
    await confirmation.locator('button.cancel-button').click();

    await expect(confirmation).toBeHidden();
    await expect(dialog).toBeVisible();

    const relationshipRow = inspector.locator(
      'app-inspector-relationships app-inspector-row',
    );

    await expect(relationshipRow).toHaveCount(1);

    await dialog.locator('button.delete-relationship-button').click();
    await expect(confirmation).toBeVisible();

    await confirmation.locator('button.confirm-button').click();

    await expect(confirmation).toBeHidden();
    await expect(dialog).toBeHidden();
    await expect(relationshipRow).toHaveCount(0);
  });
});
