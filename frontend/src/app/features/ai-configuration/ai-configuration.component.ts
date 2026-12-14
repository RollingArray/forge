/**
 * ai-configuration.component.ts
 * 
 * Author:
 * -------
 * FORGE Project
 * 
 * Purpose:
 * --------
 * Controls the AI generation configuration dialog.
 * 
 * Responsibilities:
 * ------------------
 * - Load and display effective configuration and user overrides.
 * - Manage editable settings and validate user input.
 * - Save or reset configuration and report operation outcomes.
 */

import {
  ChangeDetectionStrategy,
  Component,
  effect,
  inject,
  input,
  output,
  signal,
} from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TitleCasePipe } from '@angular/common';

import {
  AIGenerationConfigurationResponse,
  AIGenerationOverrides,
  AIGenerationConfigurationService,
  AIThinkingLevel,
} from '../../core/services/ai-generation-configuration.service';
import { NotificationService } from '../../core/services/notification.service';
import { WorkspaceService } from '../../core/services/workspace.service';
import { FormDialogComponent } from '../../shared/components/form-dialog/form-dialog.component';
import { ChoiceCardComponent } from '../../shared/components/choice-card/choice-card.component';

@Component({
  selector: 'app-ai-configuration',
  standalone: true,
  imports: [
    ChoiceCardComponent,FormsModule, TitleCasePipe, FormDialogComponent],
  templateUrl: './ai-configuration.component.html',
  styleUrl: './ai-configuration.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AIConfigurationComponent {
  readonly dataModelId = input.required<string>();
  readonly closed = output<void>();

  private readonly configurationService = inject(AIGenerationConfigurationService);
  private readonly notifications = inject(NotificationService);
  private readonly workspaceService = inject(WorkspaceService);

  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);
  readonly configuration = signal<AIGenerationConfigurationResponse | null>(null);
  readonly canEdit = signal(false);

  readonly thinkingLevels: AIThinkingLevel[] = ['low', 'medium', 'high'];

  draft: AIGenerationOverrides = {
    thinking_level: 'low',
    temperature: null,
    top_p: null,
    top_k: null,
  };

  private readonly loadForDataModel = effect(() => {
    const id = this.dataModelId();
    if (!id) return;

    this.loadAccessRole(id);
    this.loadConfiguration(id);
  });

  private loadAccessRole(dataModelId: string): void {
    this.workspaceService.getDataModels().subscribe({
      next: (dataModels) => {
        const dataModel = dataModels.find(
          (item) => item.dataModelId === dataModelId,
        );

        this.canEdit.set(
          dataModel?.accessRole === 'OWNER' ||
          dataModel?.accessRole === 'CONTRIBUTOR',
        );
      },
      error: () => this.canEdit.set(false),
    });
  }

  loadConfiguration(dataModelId = this.dataModelId()): void {
    this.loading.set(true);
    this.error.set(null);

    this.configurationService.getConfiguration(dataModelId).subscribe({
      next: (response) => {
        this.configuration.set(response);
        this.updateDraft(response);
        this.loading.set(false);
      },
      error: (error: HttpErrorResponse) => {
        this.loading.set(false);
        this.error.set(this.getErrorMessage(error));
      },
    });
  }

  save(): void {
    const id = this.dataModelId();
    if (!id || !this.canEdit() || this.saving()) return;

    const request: AIGenerationOverrides = { ...this.draft };
    this.saving.set(true);

    this.configurationService.saveConfiguration(id, request).subscribe({
      next: (response) => {
        this.configuration.set(response);
        this.updateDraft(response);
        this.saving.set(false);
        this.notifications.success(
          'Configuration saved',
          'AI generation settings have been updated for this data model.',
        );
      },
      error: (error: HttpErrorResponse) => {
        this.saving.set(false);
        this.notifications.error(
          'Unable to save configuration',
          this.getErrorMessage(error),
          error.status,
        );
      },
    });
  }

  reset(): void {
    const id = this.dataModelId();
    if (!id || !this.canEdit() || this.saving()) return;

    this.saving.set(true);

    this.configurationService.resetConfiguration(id).subscribe({
      next: (response) => {
        this.configuration.set(response);
        this.updateDraft(response);
        this.saving.set(false);
        this.notifications.success(
          'Defaults restored',
          'Data-model overrides have been removed.',
        );
      },
      error: (error: HttpErrorResponse) => {
        this.saving.set(false);
        this.notifications.error(
          'Unable to restore defaults',
          this.getErrorMessage(error),
          error.status,
        );
      },
    });
  }

  hasOverrides(): boolean {
    const overrides = this.configuration()?.overrides;
    return !!overrides && (
      overrides.thinking_level !== null ||
      overrides.temperature !== null ||
      overrides.top_p !== null ||
      overrides.top_k !== null
    );
  }

  private updateDraft(response: AIGenerationConfigurationResponse): void {
    this.draft = {
      thinking_level:
        response.overrides.thinking_level ??
        response.effective.thinking_level as AIThinkingLevel,
      temperature: response.overrides.temperature,
      top_p: response.overrides.top_p,
      top_k: response.overrides.top_k,
    };
  }

  private getErrorMessage(error: HttpErrorResponse): string {
    if (error.status === 404) {
      return 'The data model is unavailable or you do not have permission to access this configuration.';
    }
    if (error.status === 0) {
      return 'The FORGE API could not be reached. Check your connection and try again.';
    }
    const detail = error.error?.detail;
    return typeof detail === 'string'
      ? detail
      : 'An unexpected error occurred while processing the configuration.';
  }
}
