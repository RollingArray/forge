/**
 * model-studio.fixtures.ts
 * 
 * Author:
 * -------
 * FORGE Project
 * 
 * Purpose:
 * --------
 * Provides reusable Playwright fixtures and helpers for Data Model Studio E2E tests.
 * 
 * Responsibilities:
 * ------------------
 * - Create and prepare test data models and specifications.
 * - Provide reusable CSV import and model configuration workflows.
 * - Support generation scenarios with configurable entity populations.
 */

import {
  test as workspaceTest,
  expect,
  Page,
  createWorkspaceModel,
  deleteWorkspaceModel,
} from '../workspace/workspace.fixtures';

export interface ModelStudioContext {
  id: string;
  name: string;
  url: string;
}

async function fillCsvSection(page: Page, sectionName: string, csv: string): Promise<void> {
  await page
    .getByRole('tab', {
      name: sectionName,
      exact: true,
    })
    .click();

  await page.locator('#csv-section-input').fill(csv);
}

async function importPopulatedSpecification(
  page: Page,
  modelStudio: ModelStudioContext,
  compositeIdentity = false,
  includeForeignKey = true,
  includeRelationship = true,
  includeNoIdentityEntity = false,
  compositeForeignKey = false,
  includeSemanticField = false,
  customerPopulationCount = 100,
  orderPopulationCount = 200,
): Promise<void> {
  await page
    .getByRole('button', {
      name: /CSV Specification/,
    })
    .click();

  await expect(page).toHaveURL(new RegExp(`/workspace/${modelStudio.id}/specification-wizard$`));

  await expect(
    page.getByRole('heading', {
      name: 'Define your Data Model',
      exact: true,
    }),
  ).toBeVisible();

  await fillCsvSection(
    page,
    'Entities',
    [
      'entity,description,population_count,population_scaling',
      `Customer,Customer master record,${customerPopulationCount},FIXED`,
      `Order,Customer order record,${orderPopulationCount},FIXED`,
      ...(compositeForeignKey
        ? [
            'Supplier,Supplier master record,50,FIXED',
            'Vendor,Vendor master record,50,FIXED',
          ]
        : includeNoIdentityEntity
          ? ['Supplier,Supplier master record,50,FIXED']
          : []),
    ].join('\n'),
  );

  await fillCsvSection(
    page,
    'Fields & Keys',
    (
      compositeForeignKey
        ? [
            'entity,field,type,identity_position,identity_strategy,identity_start,generation_strategy,distribution,generator,minimum,maximum,minimum_length,maximum_length,character_set,pattern,semantic_description,semantic_mode,values',
            'Customer,TENANT_ID,IDENTIFIER,1,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Customer,ORGANIZATION_ID,IDENTIFIER,2,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Customer,CUSTOMER_NAME,STRING,,,,RANDOM,,RANDOM_STRING,,,8,40,ALPHANUMERIC,,,,',
            'Order,ORDER_ID,IDENTIFIER,1,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Order,TENANT_ID,IDENTIFIER,,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Order,ORGANIZATION_ID,IDENTIFIER,,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Order,REGION_ID,IDENTIFIER,,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Order,VENDOR_ID,IDENTIFIER,,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Order,SUPPLIER_ID,IDENTIFIER,,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Order,ORDER_NUMBER,STRING,,,,RANDOM,,RANDOM_STRING,,,8,24,ALPHANUMERIC,,,,',
            'Supplier,SUPPLIER_ID,IDENTIFIER,1,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Supplier,SUPPLIER_NAME,STRING,,,,RANDOM,,RANDOM_STRING,,,8,40,ALPHANUMERIC,,,,',
            'Vendor,REGION_ID,IDENTIFIER,1,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Vendor,VENDOR_ID,IDENTIFIER,2,SEQUENTIAL_ID,1,,,,,,,,,,,,',
          ]
        : [
            'entity,field,type,identity_position,identity_strategy,identity_start,generation_strategy,distribution,generator,minimum,maximum,minimum_length,maximum_length,character_set,pattern,semantic_description,semantic_mode,values',
            'Customer,CUSTOMER_ID,IDENTIFIER,1,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            includeSemanticField
              ? 'Customer,CUSTOMER_NAME,STRING,,,,RANDOM,,SEMANTIC,,,,,,,Customer legal or trading name,VOCABULARY,'
              : 'Customer,CUSTOMER_NAME,STRING,,,,RANDOM,,RANDOM_STRING,,,8,40,ALPHANUMERIC,,,,',
            'Order,ORDER_ID,IDENTIFIER,1,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            'Order,CUSTOMER_ID,IDENTIFIER,,SEQUENTIAL_ID,1,,,,,,,,,,,,',
            compositeIdentity
              ? 'Order,ORDER_NUMBER,IDENTIFIER,2,SEQUENTIAL_ID,1,,,,,,,,,,,,'
              : 'Order,ORDER_NUMBER,STRING,,,,RANDOM,,RANDOM_STRING,,,8,24,ALPHANUMERIC,,,,',
            ...(includeNoIdentityEntity
              ? [
                  'Supplier,SUPPLIER_ID,IDENTIFIER,1,SEQUENTIAL_ID,1,,,,,,,,,,,,',
                  'Supplier,SUPPLIER_NAME,STRING,,,,RANDOM,,RANDOM_STRING,,,8,40,ALPHANUMERIC,,,,',
                ]
              : []),
          ]
    ).join('\n'),
  );

  await fillCsvSection(
    page,
    'Foreign Keys',
    [
      'source_entity,source_fields,target_entity',
      ...(includeForeignKey
        ? [
            compositeForeignKey
              ? 'Order,"[""TENANT_ID"",""ORGANIZATION_ID""]",Customer'
              : 'Order,"[""CUSTOMER_ID""]",Customer',
          ]
        : []),
    ].join('\n'),
  );

  await fillCsvSection(
    page,
    'Relationships',
    [
      'source_entity,target_entity,type,source_participation,target_participation',
      ...(includeRelationship
        ? ['Customer,Order,ONE_TO_MANY,MANDATORY,OPTIONAL']
        : []),
    ].join('\n'),
  );

  await fillCsvSection(page, 'Constraints', 'entity,field,operator,value');

  await page
    .getByRole('button', {
      name: /^Prepare replacement$/,
    })
    .click();

  await expect(page).toHaveURL(new RegExp(`/workspace/${modelStudio.id}/model-validation$`), {
    timeout: 60_000,
  });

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

  // Wait until canonical validation findings have rendered.
  await expect(page.locator('app-model-validation-findings .finding-row').first()).toBeVisible({
    timeout: 60_000,
  });

  await expect(confirmButton).toBeEnabled({ timeout: 5_000 });

  page.once('dialog', async (dialog) => {
    await dialog.accept();
  });

  await confirmButton.click();

  await expect(page.getByText('Specification replacement complete')).toBeVisible({
    timeout: 60_000,
  });

  await expect(page).toHaveURL(new RegExp(`/workspace/${modelStudio.id}/model-validation$`));

  // Return to Model Studio without relying on an unverified button label.
  await page.goto(modelStudio.url);

  await expect(
    page.getByRole('heading', {
      name: 'Model Studio',
      exact: true,
    }),
  ).toBeVisible();
}

export const test = workspaceTest.extend<{
  modelStudio: ModelStudioContext;
  populatedModelStudio: ModelStudioContext;
  semanticModelStudio: ModelStudioContext;
  multiChunkSemanticModelStudio: ModelStudioContext;
  secondSemanticModelStudio: ModelStudioContext;
  compositeIdentityModelStudio: ModelStudioContext;
  foreignKeyCreateModelStudio: ModelStudioContext;
  foreignKeyNoIdentityModelStudio: ModelStudioContext;
  foreignKeyNoDependencyModelStudio: ModelStudioContext;
  compositeForeignKeyCreateModelStudio: ModelStudioContext;
  compositeForeignKeyModelStudio: ModelStudioContext;
  compositeForeignKeyNoDependencyModelStudio: ModelStudioContext;
  compositeForeignKeyNoIdentityModelStudio: ModelStudioContext;
}>({
  modelStudio: async ({ page, workspaceModel }, use) => {
    await workspaceModel.card.click();

    await expect(page).toHaveURL(/\/workspace\/[^/]+\/model-studio$/, { timeout: 30_000 });

    const modelStudioUrl = page.url();
    const match = modelStudioUrl.match(/\/workspace\/([^/]+)\/model-studio$/);

    expect(
      match,
      'Expected to extract the test-owned Data Model ID from the Model Studio URL',
    ).not.toBeNull();

    await use({
      id: match![1],
      name: workspaceModel.name,
      url: modelStudioUrl,
    });
  },

  populatedModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(page, modelStudio);
    await use(modelStudio);
  },

  semanticModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(
      page, modelStudio, false, true, true, false, false, true,
    );
    await use(modelStudio);
  },

  multiChunkSemanticModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(
      page, modelStudio, false, true, true, false, false, true, 1200, 1200,
    );
    await use(modelStudio);
  },

  secondSemanticModelStudio: async ({ page, semanticModelStudio }, use) => {
    const secondModel = await createWorkspaceModel(page);

    try {
      await secondModel.card.click();

      await expect(page).toHaveURL(
        /\/workspace\/[^/]+\/model-studio$/,
        { timeout: 30_000 },
      );

      const match = page.url().match(/\/workspace\/([^/]+)\/model-studio$/);
      expect(match, 'Expected to extract the second Data Model ID').not.toBeNull();

      const secondContext: ModelStudioContext = {
        id: match![1],
        name: secondModel.name,
        url: page.url(),
      };

      await importPopulatedSpecification(
        page, secondContext, false, true, true, false, false, true,
      );

      await use(secondContext);
    } finally {
      await deleteWorkspaceModel(page, secondModel.name);
    }
  },

  compositeIdentityModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(page, modelStudio, true);
    await use(modelStudio);
  },

  foreignKeyCreateModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(page, modelStudio, false, false, false);
    await use(modelStudio);
  },

  foreignKeyNoIdentityModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(page, modelStudio, false, false, false, true);
    await use(modelStudio);
  },

  foreignKeyNoDependencyModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(page, modelStudio, false, true, false);
    await use(modelStudio);
  },

  compositeForeignKeyCreateModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(
      page, modelStudio, false, false, false, false, true,
    );
    await use(modelStudio);
  },

  compositeForeignKeyModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(
      page, modelStudio, false, true, true, false, true,
    );
    await use(modelStudio);
  },

  compositeForeignKeyNoDependencyModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(
      page, modelStudio, false, true, false, false, true,
    );
    await use(modelStudio);
  },

  compositeForeignKeyNoIdentityModelStudio: async ({ page, modelStudio }, use) => {
    await importPopulatedSpecification(
      page, modelStudio, false, false, false, false, true,
    );
    await use(modelStudio);
  },
});

export { expect };
