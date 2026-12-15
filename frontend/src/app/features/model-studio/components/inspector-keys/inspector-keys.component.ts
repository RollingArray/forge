/**
 * inspector-keys.component.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Presents identity fields and editing actions for a selected entity.
 *
 * Responsibilities:
 * -----------------
 * - Accept the selected entity's identity field data.
 * - Expose the identity editing action to the parent workflow.
 * - Provide the state required by the inspector template.
 */

import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';
import { EmptyStateComponent } from '../../../../shared/components/empty-state/empty-state.component';
import { InspectorShellComponent } from '../inspector-shell/inspector-shell.component';
import { InspectorRowComponent } from '../inspector-row/inspector-row.component';

@Component({
  selector: 'app-inspector-keys',
  standalone: true,
  imports: [EmptyStateComponent, InspectorShellComponent, InspectorRowComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './inspector-keys.component.html',
  styleUrl: './inspector-keys.component.css',
})
export class InspectorKeysComponent {
  readonly identityFields = input<string[]>([]);
  readonly editIdentity = output<void>();
}
