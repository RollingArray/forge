/**
 * File: analysis-lifecycle-state.component.ts
 * Analysis Lifecycle State
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Provides a consistent status presentation for asynchronous analysis workflows.
 *
 * Responsibilities:
 * -----------------
 * - Display loading, ready, running, error and unavailable states.
 * - Present optional details and projected progress content.
 * - Expose an optional user action with loading-state handling.
 */

import {
  ChangeDetectionStrategy,
  Component,
  input,
  output,
} from '@angular/core';

import { ForgeButtonComponent } from '../forge-button/forge-button.component';
import { WorkspaceHeaderComponent } from '../workspace-header/workspace-header.component';
import { WorkspaceSectionComponent } from '../workspace-section/workspace-section.component';

export type AnalysisLifecycleState =
  | 'loading'
  | 'ready'
  | 'running'
  | 'error'
  | 'unavailable';

@Component({
  selector: 'app-analysis-lifecycle-state',
  standalone: true,
  imports: [
    ForgeButtonComponent,
    WorkspaceSectionComponent,
    WorkspaceHeaderComponent,
  ],
  templateUrl: './analysis-lifecycle-state.component.html',
  styleUrl: './analysis-lifecycle-state.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AnalysisLifecycleStateComponent {
  readonly state = input.required<AnalysisLifecycleState>();
  readonly eyebrow = input.required<string>();
  readonly title = input.required<string>();
  readonly description = input.required<string>();
  readonly actionLabel = input<string | undefined>(undefined);
  readonly actionLoading = input(false);
  readonly detail = input<string | null>(null);
  readonly action = output<void>();
}
