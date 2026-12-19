/**
 * workflow-action-bar.component.ts
 * 
 * Author:
 * -------
 * Ranjoy Sen
 * 
 * Purpose:
 * --------
 * Provides the reusable action bar component for FORGE workflow pages.
 * 
 * Responsibilities:
 * ------------------
 * - Expose configurable action labels, icons, and disabled states.
 * - Render workflow actions through the shared button component.
 * - Emit user actions to the containing workflow page.
 */

/**
 * ============================================================================
 * FORGE — Framework for Observed Rules & Engineered Data
 * ============================================================================
 *
 * File: workflow-action-bar.component.ts
 * Purpose: Provides the reusable workflow action bar for FORGE workflow pages.
 *
 * Author: Ranjoy Sen
 * Email: ranjoy.sen@collins.com
 *
 * ============================================================================
 */

import {
  ChangeDetectionStrategy,
  Component,
  input,
  output,
} from '@angular/core';
import { ForgeButtonComponent } from '../forge-button/forge-button.component';

@Component({
  selector: 'app-workflow-action-bar',
  standalone: true,
  imports: [ForgeButtonComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './workflow-action-bar.component.html',
  styleUrl: './workflow-action-bar.component.css',
})
export class WorkflowActionBarComponent {
  readonly icon = input('fact_check');
  readonly title = input.required<string>();
  readonly description = input.required<string>();

  readonly secondaryLabel = input('');
  readonly secondaryIcon = input('arrow_back');
  readonly secondaryDisabled = input(false);

  readonly contextualActionLabel = input('');
  readonly contextualActionIcon = input('pause');
  readonly contextualActionDisabled = input(false);

  // Optional workflow-specific action, displayed immediately before primary.
  readonly auxiliaryLabel = input('');
  readonly auxiliaryIcon = input('tune');
  readonly auxiliaryDisabled = input(false);

  readonly primaryLabel = input.required<string>();
  readonly primaryIcon = input('arrow_forward');
  readonly primaryDisabled = input(false);

  readonly secondaryAction = output<void>();
  readonly contextualAction = output<void>();
  readonly auxiliaryAction = output<void>();
  readonly primaryAction = output<void>();

  handleSecondaryAction(): void {
    if (this.secondaryDisabled()) {
      return;
    }

    this.secondaryAction.emit();
  }

  handleContextualAction(): void {
    if (this.contextualActionDisabled()) {
      return;
    }

    this.contextualAction.emit();
  }

  handleAuxiliaryAction(): void {
    if (!this.auxiliaryLabel() || this.auxiliaryDisabled()) {
      return;
    }

    this.auxiliaryAction.emit();
  }

  handlePrimaryAction(): void {
    if (this.primaryDisabled()) {
      return;
    }

    this.primaryAction.emit();
  }
}
