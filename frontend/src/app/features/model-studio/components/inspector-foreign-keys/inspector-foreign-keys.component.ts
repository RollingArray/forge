/**
 * inspector-foreign-keys.component.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Presents foreign-key mappings for a selected entity.
 *
 * Responsibilities:
 * -----------------
 * - Accept entity and foreign-key mapping data.
 * - Expose actions for creating and managing foreign-key mappings.
 * - Provide the state and events required by the inspector template.
 */

import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';
import { EmptyStateComponent } from '../../../../shared/components/empty-state/empty-state.component';
import { InspectorShellComponent } from '../inspector-shell/inspector-shell.component';
import { InspectorRowComponent } from '../inspector-row/inspector-row.component';
import { ForgeForeignKey } from '../../../../core/interfaces/forge-foreign-key.interface';

@Component({
  selector: 'app-inspector-foreign-keys',
  standalone: true,
  imports: [EmptyStateComponent, InspectorShellComponent, InspectorRowComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './inspector-foreign-keys.component.html',
  styleUrl: './inspector-foreign-keys.component.css',
})
export class InspectorForeignKeysComponent {
  readonly foreignKeys = input<ForgeForeignKey[]>([]);
  readonly entityName = input.required<string>();
  readonly addForeignKey = output<string>();
  readonly editForeignKey = output<ForgeForeignKey>();
}
