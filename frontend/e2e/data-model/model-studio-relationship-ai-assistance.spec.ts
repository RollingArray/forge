/**
 * MS19 - Relationship AI Assistance E2E
 * Independent model per scenario; deterministic AI endpoint responses.
 */
import { test, expect } from './model-studio.fixtures';
import type { Page, Locator } from '@playwright/test';

test.describe.configure({ timeout: 120_000 });

const CAP = '/api/v1/ai/capabilities';
const PROPOSE = '/api/v1/ai/relationships/propose';
const ACTIVITY = '/api/v1/ai/proposals/activity';
const RELATIONSHIP_PROMPT =
  'Each Order belongs to one Customer, and a Customer can have many Orders.';
const PROPOSAL = {
  source_entity: 'Customer',
  source_field: 'CUSTOMER_ID',
  target_entity: 'Order',
  target_field: 'CUSTOMER_ID',
  type: 'ONE_TO_MANY',
  source_participation: 'MANDATORY',
  target_participation: 'OPTIONAL',
};

type ProposalResponse = {
  proposal_id: string;
  status: 'PROPOSE' | 'CLARIFY' | 'UNSUPPORTED';
  message: string;
  proposal: typeof PROPOSAL | null;
};

function proposed(id = 'ms19-proposal-001'): ProposalResponse {
  return {
    proposal_id: id,
    status: 'PROPOSE',
    message: 'The relationship between Customer and Order is clear.',
    proposal: { ...PROPOSAL },
  };
}

async function mockCapability(page: Page, available = true): Promise<void> {
  await page.route(`**${CAP}`, (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({
      available,
      provider: 'ms19-e2e',
      mode: 'mock',
      model: available ? 'ms19-e2e-model' : null,
      message: available
        ? 'FORGE AI relationship authoring is available.'
        : 'FORGE AI is currently unavailable.',
    }),
  }));
}

async function mockProposal(
  page: Page,
  value: ProposalResponse,
): Promise<void> {
  await page.route(`**${PROPOSE}`, (route) => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify(value),
  }));
}

async function openForeignKeyInspector(
  page: Page,
  entityName: string,
): Promise<Locator> {
  const node = page.locator('app-model-studio-entity-node')
    .filter({ hasText: entityName });
  await expect(node).toHaveCount(1);
  await node.click();

  const inspector = page.locator('app-model-studio-entity-inspector');
  await inspector.getByRole('button', { name: 'Foreign Keys', exact: true }).click();
  await expect(inspector.locator('app-inspector-foreign-keys')).toBeVisible();
  return inspector;
}

async function ensureForeignKey(page: Page): Promise<void> {
  const inspector = await openForeignKeyInspector(page, 'Order');
  const add = inspector.locator(
    'app-inspector-foreign-keys button.empty-action, ' +
    'app-inspector-foreign-keys button.inspector-action',
  );
  await expect(add).toHaveCount(1);
  await add.click();

  const dialog = page.getByRole('dialog', { name: 'Add Foreign Key', exact: true });
  await expect(dialog).toBeVisible();
  await dialog.locator('select').selectOption('Customer');
  await expect(dialog.locator('button.save-button')).toBeEnabled();
  await dialog.locator('button.save-button').click();
  await expect(dialog).toBeHidden();
}

async function openRelationshipDialog(page: Page): Promise<Locator> {
  const inspector = page.locator('app-model-studio-entity-inspector');
  await inspector.getByRole('button', { name: /Relationships/ }).click();
  const relationshipInspector = inspector.locator('app-inspector-relationships');
  await expect(relationshipInspector).toBeVisible();

  const add = relationshipInspector.locator(
    'button.empty-action, button.inspector-action',
  );
  await expect(add).toHaveCount(1);
  await add.click();

  const dialog = page.getByRole('dialog', {
    name: 'Add Relationship',
    exact: true,
  });
  await expect(dialog).toBeVisible();
  return dialog;
}

async function openRelationship(
  page: Page,
  modelId: string,
  withForeignKey = true,
): Promise<Locator> {
  await mockCapability(page);
  await page.goto(`/workspace/${modelId}/model-studio`);
  if (withForeignKey) {
    await ensureForeignKey(page);
    // Re-select the relationship's source entity after creating the FK.
    const customerNode = page.locator('app-model-studio-entity-node')
      .filter({ hasText: 'Customer' });
    await expect(customerNode).toHaveCount(1);
    await customerNode.click();
  } else {
    const customerNode = page.locator('app-model-studio-entity-node')
      .filter({ hasText: 'Customer' });
    await expect(customerNode).toHaveCount(1);
    await customerNode.click();
  }
  return openRelationshipDialog(page);
}

function aiPanel(dialog: Locator): Locator {
  return dialog.locator('app-ai-assist-panel');
}

function prompt(dialog: Locator): Locator {
  return aiPanel(dialog).locator('textarea');
}

function generate(dialog: Locator): Locator {
  return aiPanel(dialog).locator(
    '.ai-assist-input-footer app-forge-button button.forge-button',
  );
}

async function submit(dialog: Locator, value = RELATIONSHIP_PROMPT): Promise<void> {
  await prompt(dialog).fill(value);
  await generate(dialog).click();
}

async function expectProposalDisplayed(dialog: Locator): Promise<void> {
  const proposal = dialog.locator('.relationship-ai-proposal');
  await expect(proposal).toBeVisible();
  await expect(proposal.locator('.proposal-endpoint').nth(0)).toContainText('Customer');
  await expect(proposal.locator('.proposal-endpoint').nth(1)).toContainText('Order');
}

async function cleanupRelationshipDialog(dialog: Locator): Promise<void> {
  if (await dialog.isVisible()) {
    await dialog.getByRole('button', { name: 'Cancel', exact: true }).click();
    await expect(dialog).toBeHidden();
  }
}

test.describe('MS19 - Relationship AI assistance', () => {
  test('MS19-01: Check AI capability and examples', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    await expect(aiPanel(dialog)).toBeVisible();
    await expect(aiPanel(dialog)).toContainText('FORGE AI');
    await expect(aiPanel(dialog)).toContainText('One-to-many');
    await expect(aiPanel(dialog)).toContainText('Optional relationship');
    await expect(aiPanel(dialog)).toContainText('One-to-one');
    await expect(aiPanel(dialog)).toContainText('Many-to-many');
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-02: Submit relationship prompt', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    let requestBody: Record<string, unknown> | undefined;
    await page.route(`**${PROPOSE}`, async (route) => {
      requestBody = route.request().postDataJSON() as Record<string, unknown>;
      await route.fulfill({
        status: 200, contentType: 'application/json',
        body: JSON.stringify(proposed()),
      });
    });

    await submit(dialog);
    await expectProposalDisplayed(dialog);
    expect(requestBody).toMatchObject({
      data_model_id: foreignKeyCreateModelStudio.id,
      regenerate: false,
      mode: 'CREATE',
      request: RELATIONSHIP_PROMPT,
    });
    expect(requestBody?.entities).toEqual(expect.arrayContaining([
      expect.objectContaining({ name: 'Customer' }),
      expect.objectContaining({ name: 'Order' }),
    ]));
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-03: Submit empty prompt is blocked', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    let requestCount = 0;
    await page.route(`**${PROPOSE}`, async (route) => {
      requestCount += 1;
      await route.fulfill({
        status: 200, contentType: 'application/json',
        body: JSON.stringify(proposed()),
      });
    });

    await prompt(dialog).fill('   ');
    await expect(generate(dialog)).toBeDisabled();
    expect(requestCount).toBe(0);
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-04: Receive source and target proposal', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    await mockProposal(page, proposed());
    await submit(dialog);
    await expectProposalDisplayed(dialog);
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-05: Receive type and participation proposal', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    await mockProposal(page, proposed());
    await submit(dialog);
    const details = dialog.locator('.proposal-details');
    await expect(details).toContainText('ONE_TO_MANY');
    await expect(details).toContainText('Mandatory');
    await expect(details).toContainText('Optional');
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-06: Receive CLARIFY response', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    await mockProposal(page, {
      proposal_id: 'ms19-clarify-001',
      status: 'CLARIFY',
      message: 'Please clarify whether every Order must belong to a Customer.',
      proposal: null,
    });
    await submit(dialog);
    await expect(dialog.locator('.relationship-ai-response')).toContainText(
      'More information needed',
    );
    await expect(dialog.locator('.relationship-ai-response')).toContainText(
      'Please clarify whether every Order must belong to a Customer.',
    );
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-07: Receive UNSUPPORTED response', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    await mockProposal(page, {
      proposal_id: 'ms19-unsupported-001',
      status: 'UNSUPPORTED',
      message: 'The requested relationship cannot be represented.',
      proposal: null,
    });
    await submit(dialog);
    await expect(dialog.locator('.relationship-ai-response')).toContainText(
      'Relationship not supported',
    );
    await expect(dialog.locator('.relationship-ai-response')).toContainText(
      'The requested relationship cannot be represented.',
    );
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-08: Simulate API error', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    await page.route(`**${PROPOSE}`, (route) => route.fulfill({
      status: 503,
      contentType: 'application/json',
      body: JSON.stringify({ detail: 'Relationship proposal service unavailable.' }),
    }));
    await submit(dialog);
    await expect(dialog.locator('.relationship-ai-response')).toContainText(
      'Relationship proposal service unavailable.',
    );
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-09: Regenerate proposal', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    const bodies: Array<Record<string, unknown>> = [];
    await page.route(`**${PROPOSE}`, async (route) => {
      bodies.push(route.request().postDataJSON() as Record<string, unknown>);
      await route.fulfill({
        status: 200, contentType: 'application/json',
        body: JSON.stringify(proposed(`ms19-proposal-${bodies.length}`)),
      });
    });
    await submit(dialog);
    await expectProposalDisplayed(dialog);
    await dialog.locator('.regenerate-button').click();
    await expect(dialog.locator('.relationship-ai-proposal')).toBeVisible();
    expect(bodies).toHaveLength(2);
    expect(bodies[0].regenerate).toBe(false);
    expect(bodies[1].regenerate).toBe(true);
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-10: Apply proposal populates all five settings', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    await mockProposal(page, proposed());
    await submit(dialog);
    await dialog.getByRole('button', { name: 'Apply to Relationship' }).click();

    await expect(dialog.locator('.relationship-ai-proposal')).toHaveCount(0);
    await expect(dialog.locator('.contextual-entity').first()).toContainText('Customer');
    await expect(dialog.locator('select').last()).toHaveValue('Order');
    await expect(dialog.locator('.relationship-option--selected')).toContainText(
      'One-to-Many',
    );
    const participation = dialog.locator('.participation-card');
    await expect(participation).toHaveCount(2);
    await expect(participation.nth(0).getByRole('button', {
      name: 'Every record', exact: true,
    })).toHaveClass(/active/);
    await expect(participation.nth(1).getByRole('button', {
      name: 'Some records', exact: true,
    })).toHaveClass(/active/);
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-11: Record acceptance activity', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    await mockProposal(page, proposed('ms19-accepted-001'));
    let activityBody: Record<string, unknown> | undefined;
    const activity = page.waitForRequest((request) =>
      request.method() === 'POST' &&
      new URL(request.url()).pathname.endsWith(ACTIVITY),
    );
    await submit(dialog);
    await expectProposalDisplayed(dialog);
    await dialog.getByRole('button', { name: 'Apply to Relationship' }).click();
    const request = await activity;
    activityBody = request.postDataJSON() as Record<string, unknown>;
    expect(activityBody).toMatchObject({
      data_model_id: foreignKeyCreateModelStudio.id,
      proposal_type: 'relationship',
      proposal_id: 'ms19-accepted-001',
      action: 'ACCEPTED',
    });
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-12: Apply proposal without compatible FK cannot be saved', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(
      page, foreignKeyCreateModelStudio.id, false,
    );
    await mockProposal(page, proposed());
    await submit(dialog);
    await expectProposalDisplayed(dialog);
    await dialog.getByRole('button', { name: 'Apply to Relationship' }).click();

    await expect(dialog.getByText(
      'No compatible foreign key exists between these entities. Define a foreign key first.',
      { exact: true },
    )).toBeVisible();
    await expect(dialog.locator('.relationship-section')).toHaveCount(0);
    await expect(dialog.locator('button.save-button')).toBeDisabled();
    await cleanupRelationshipDialog(dialog);
  });

  test('MS19-13: Save reviewed relationship', async ({
    page, foreignKeyCreateModelStudio,
  }) => {
    const dialog = await openRelationship(page, foreignKeyCreateModelStudio.id);
    await mockProposal(page, proposed('ms19-persisted-001'));
    await submit(dialog);
    await dialog.getByRole('button', { name: 'Apply to Relationship' }).click();

    const saveResponse = page.waitForResponse((response) => {
      const request = response.request();
      return request.method() === 'POST' &&
        new URL(response.url()).pathname.includes(
          `/data-models/${foreignKeyCreateModelStudio.id}/specification`,
        ) &&
        new URL(response.url()).pathname.endsWith('/relationships');
    });
    await dialog.locator('button.save-button').click();
    const response = await saveResponse;
    expect(response.status()).toBe(201);
    await expect(dialog).toBeHidden();

    await page.reload();
    const customerNode = page.locator('app-model-studio-entity-node')
      .filter({ hasText: 'Customer' });
    await expect(customerNode).toHaveCount(1);
    await customerNode.click();
    const inspector = page.locator('app-model-studio-entity-inspector');
    await inspector.getByRole('button', { name: /Relationships/ }).click();
    const row = inspector.locator('app-inspector-relationships app-inspector-row');
    await expect(row).toContainText('Customer');
    await expect(row).toContainText('Order');
    await expect(row).toContainText('One to many');
  });
});
