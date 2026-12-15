/**
 * artifact-preview.component.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Presents a preview of a generated artifact.
 *
 * Responsibilities:
 * -----------------
 * - Display artifact preview content and associated metadata.
 * - Manage preview state and user interactions.
 * - Expose preview actions to consuming results components.
 */

import {
  ChangeDetectionStrategy,
  Component,
  computed,
  input,
  output,
  signal,
} from '@angular/core';
import { CommonModule } from '@angular/common';

import type { GenerationArtifactPreview } from '../../../../core/interfaces/generation-artifact-preview.interface';
import type { GenerationArtifact } from '../../../../core/interfaces/generation-artifact.interface';
import { WorkspaceSectionComponent } from '../../../../shared/components/workspace-section/workspace-section.component';
import { WorkspaceHeaderComponent } from '../../../../shared/components/workspace-header/workspace-header.component';
import { WorkspaceSimpleTableComponent } from '../../../../shared/components/workspace-simple-table/workspace-simple-table.component';
import { WorkspaceSimpleTableColumn } from '../../../../shared/components/workspace-simple-table/workspace-simple-table.models';

@Component({
  selector: 'app-artifact-preview',
  standalone: true,
  imports: [
    CommonModule,
    WorkspaceSectionComponent,
    WorkspaceHeaderComponent,
    WorkspaceSimpleTableComponent,
  ],
  templateUrl: './artifact-preview.component.html',
  styleUrl: './artifact-preview.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ArtifactPreviewComponent {
  readonly artifact = input<GenerationArtifact | null>(null);
  readonly preview = input<GenerationArtifactPreview | null>(null);
  readonly loading = input(false);
  readonly error = input<string | null>(null);

  readonly downloadRequested = output<GenerationArtifact>();
  readonly viewDataRequested = output<GenerationArtifact>();

  readonly searchTerm = signal('');

  readonly tableColumns = computed<
    readonly WorkspaceSimpleTableColumn<Record<string, unknown>>[]
  >(() =>
    (this.preview()?.columns ?? []).map((column) => ({
      key: column,
      label: column,
    })),
  );

  readonly filteredRows = computed(() => {
    const preview = this.preview();
    const searchTerm = this.searchTerm().trim().toLowerCase();

    if (!preview || !searchTerm) {
      return preview?.rows ?? [];
    }

    return preview.rows.filter((row) =>
      preview.columns.some((column) =>
        String(row[column] ?? '')
          .toLowerCase()
          .includes(searchTerm),
      ),
    );
  });

  updateSearchTerm(value: string): void {
    this.searchTerm.set(value);
  }

  viewFullData(): void {
    const artifact = this.artifact();
    if (artifact) {
      this.viewDataRequested.emit(artifact);
    }
  }

  handleToolbarAction(actionId: string): void {
    if (actionId === 'download') {
      this.download();
    } else if (actionId === 'view-full-dataset') {
      this.viewFullData();
    }
  }

  download(): void {
    const artifact = this.artifact();

    if (artifact) {
      this.downloadRequested.emit(artifact);
    }
  }
}
