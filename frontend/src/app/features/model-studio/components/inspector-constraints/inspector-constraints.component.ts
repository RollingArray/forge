/**
 * inspector-constraints.component.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Presents and manages the constraints inspector for a selected entity.
 *
 * Responsibilities:
 * -----------------
 * - Accept the selected entity's constraint data.
 * - Expose constraint editing actions to the parent workflow.
 * - Provide the state and events required by the inspector template.
 */

import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';
import { EmptyStateComponent } from '../../../../shared/components/empty-state/empty-state.component';
import { InspectorRowComponent } from '../inspector-row/inspector-row.component';
import { InspectorShellComponent } from '../inspector-shell/inspector-shell.component';
import { ForgeConstraint } from '../../../../core/interfaces/forge-constraint.interface';

@Component({
  selector: 'app-inspector-constraints',
  standalone: true,
  imports: [EmptyStateComponent, InspectorShellComponent, InspectorRowComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './inspector-constraints.component.html',
  styleUrl: './inspector-constraints.component.css',
})
export class InspectorConstraintsComponent {
  readonly constraints = input<ForgeConstraint[]>([]);
  readonly addConstraint = output<void>();
  readonly editConstraint = output<ForgeConstraint>();
}
