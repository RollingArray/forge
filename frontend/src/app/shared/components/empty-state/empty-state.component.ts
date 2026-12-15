/**
 * empty-state.component.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Provides a reusable empty-state component for FORGE screens.
 *
 * Responsibilities:
 * -----------------
 * - Accept the icon, title and description as inputs.
 * - Support an optional action label.
 * - Emit the action event to the consuming component.
 */

import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';

@Component({
  selector: 'app-empty-state',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './empty-state.component.html',
  styleUrl: './empty-state.component.css',
})
export class EmptyStateComponent {
  readonly icon = input.required<string>();
  readonly title = input.required<string>();
  readonly description = input.required<string>();
  readonly actionLabel = input<string | undefined>(undefined);
  readonly action = output<void>();
}
