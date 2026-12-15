/**
 * results-quality-analysis.component.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Coordinates independent quality analysis for a generation job.
 *
 * Responsibilities:
 * -----------------
 * - Load analysis status and quality report data.
 * - Subscribe to live analysis progress and manage user actions.
 * - Present quality metrics and evidence from the completed analysis.
 */

import { CommonModule } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  computed,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Subscription } from 'rxjs';
import { ActivatedRoute, Router } from '@angular/router';

import { WorkflowPageComponent } from '../../shared/components/workflow-page/workflow-page.component';
import { WorkflowRowComponent } from '../../shared/components/workflow-row/workflow-row.component';
import { AnalysisProgressComponent } from '../../shared/components/analysis-progress/analysis-progress.component';
import { AnalysisLifecycleStateComponent } from '../../shared/components/analysis-lifecycle-state/analysis-lifecycle-state.component';
import {
  WorkflowStep,
  WorkflowStepItem,
} from '../../shared/components/workflow-stepper/workflow-stepper.component';
import { MetricCardData } from '../../shared/components/metric-grid/metric-card-data';

import type { GenerationAnalysisStatusResponse } from '../../core/interfaces/generation-analysis-status-response.interface';
import type { GenerationQualityDimensions } from '../../core/interfaces/generation-quality-dimensions.interface';
import { GenerationService } from '../generate/services/generation.service';
import { GenerationAnalysisStreamService } from '../generate/services/generation-analysis-stream.service';
import { ForgeSpecification } from '../../core/interfaces/forge-specification.interface';
import { SpecificationService } from '../../core/services/specification.service';
import { QualityEvidenceItem } from '../../core/interfaces/quality-evidence-item.interface';
import { QualityEvidenceSection } from '../../core/interfaces/quality-evidence-section.interface';
import { ResultsQualityAnalysisSummaryComponent } from './components/results-quality-analysis-summary/results-quality-analysis-summary.component';
import { QualityEvidenceComponent } from './components/quality-evidence/quality-evidence.component';


@Component({
  selector: 'app-results-quality-analysis',
  standalone: true,
  imports: [
    CommonModule,
    WorkflowPageComponent,
    WorkflowRowComponent,
    AnalysisProgressComponent,
    AnalysisLifecycleStateComponent,
    ResultsQualityAnalysisSummaryComponent,
    QualityEvidenceComponent,
  ],
  templateUrl: './results-quality-analysis.component.html',
  styleUrl: './results-quality-analysis.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ResultsQualityAnalysisComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly generationService = inject(GenerationService);
  private readonly analysisStream = inject(GenerationAnalysisStreamService);
  private readonly specificationService = inject(SpecificationService);
  private readonly destroyRef = inject(DestroyRef);
  private analysisStreamSubscription: Subscription | null = null;

  readonly dataModelId = this.route.snapshot.paramMap.get('dataModelId') ?? '';
  readonly jobId = this.route.snapshot.paramMap.get('jobId') ?? '';

  readonly steps: readonly WorkflowStepItem[] = [
    { id: 'model', number: 1, label: 'Model' },
    { id: 'validate', number: 2, label: 'Validate' },
    { id: 'population', number: 3, label: 'Population' },
    { id: 'generate', number: 4, label: 'Generate' },
    { id: 'results', number: 5, label: 'Results' },
  ];

  readonly activeStep: WorkflowStep = 'results';

  readonly analysisStatus = signal<GenerationAnalysisStatusResponse | null>(null);
  readonly qualityReport = signal<GenerationQualityDimensions | null>(null);
  readonly actionLoading = signal(false);
  readonly actionError = signal<string | null>(null);
  readonly specification = signal<ForgeSpecification | null>(null);
  readonly modelName = computed(() => this.specification()?.model.name ?? 'Data Model');
  readonly modelDescription = computed(() => this.specification()?.model.description ?? '');
  readonly loading = signal(true);
  readonly loadError = signal<string | null>(null);

  readonly quality = computed<GenerationQualityDimensions | null>(
    () => this.qualityReport(),
  );

  readonly populationFidelityProfile = computed<Record<string, unknown>>(
    () => this.asRecord(this.quality()?.population_fidelity),
  );

  readonly distributionFidelityProfile = computed<Record<string, unknown>>(
    () => this.asRecord(this.quality()?.distribution_fidelity),
  );

  readonly metrics = computed<MetricCardData[]>(() => {
    const quality = this.quality();
    if (!quality) {
      return [];
    }

    return [
      {
        label: 'Population fidelity',
        value: this.metricValue(
          'population_fidelity',
          'fidelity_rate',
          (value) => `${(value * 100).toFixed(1)}%`,
        ),
        description: 'Requested population achieved',
        icon: 'verified',
      },
      {
        label: 'Relationships analyzed',
        value: this.metricValue(
          'relationship_fidelity',
          'relationships_analyzed',
        ),
        description: 'Relationships evaluated',
        icon: 'account_tree',
      },
      {
        label: 'Distributions analyzed',
        value: this.metricValue(
          'distribution_fidelity',
          'fields_analyzed',
        ),
        description: 'Fields analyzed for distributions',
        icon: 'pie_chart',
      },
      {
        label: 'Numeric fields analyzed',
        value: this.metricValue(
          'statistical_fidelity',
          'numeric_fields_analyzed',
        ),
        description: 'Numeric fields evaluated',
        icon: 'query_stats',
      },
      {
        label: 'Identity spaces analyzed',
        value: this.metricValue(
          'identity_space_utilization',
          'entities_analyzed',
        ),
        description: 'Entity identity spaces evaluated',
        icon: 'key',
      },
    ];
  });

  readonly evidenceSections = computed<QualityEvidenceSection[]>(() => {
    const quality = this.quality();
    if (!quality) {
      return [];
    }

    const descriptions: Record<string, string> = {
      population_fidelity: 'How closely generated row counts match the requested population.',
      distribution_fidelity: 'Coverage of field-level distribution analysis.',
      relationship_fidelity: 'Evaluation of relationships between generated entities.',
      identity_space_utilization: 'Analysis of entity identity-space utilization.',
      statistical_fidelity: 'Statistical analysis of numeric fields.',
    };

    const dimensions: (keyof GenerationQualityDimensions)[] = [
      'population_fidelity',
      'distribution_fidelity',
      'relationship_fidelity',
      'identity_space_utilization',
      'statistical_fidelity',
    ];

    return dimensions.map((key) => {
      const raw = quality[key];
      return {
        key,
        title: this.titleFromKey(key),
        description: descriptions[key],
        items: this.flattenEvidence(this.asRecord(raw)),
        evidence: this.asRecord(raw),
      };
    });
  });

  constructor() {
    this.loadSpecification();
    this.loadQualityStatus();
  }

  private loadSpecification(): void {
    if (!this.dataModelId) return;
    this.specificationService.getSpecification(this.dataModelId)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (specification) => this.specification.set(specification),
        error: () => {
          // Keep quality analysis available if model metadata cannot load.
        },
      });
  }

  selectStep(step: WorkflowStep): void {
    if (!this.dataModelId) {
      return;
    }

    switch (step) {
      case 'model':
        this.router.navigate(['/workspace', this.dataModelId, 'data-model', 'studio']);
        break;
      case 'validate':
        this.router.navigate(['/workspace', this.dataModelId, 'data-model', 'validation']);
        break;
      case 'population':
        this.router.navigate(['/workspace', this.dataModelId, 'data-model', 'population']);
        break;
      case 'generate':
        this.router.navigate(['/workspace', this.dataModelId, 'data-model', 'generate']);
        break;
      case 'results':
        this.backToResults();
        break;
    }
  }

  backToResults(): void {
    if (!this.dataModelId || !this.jobId) {
      return;
    }

    this.router.navigate([
      '/workspace',
      this.dataModelId,
      'data-model',
      'results',
      this.jobId,
    ]);
  }

  private loadQualityStatus(): void {
    if (!this.dataModelId || !this.jobId) {
      this.loadError.set('The data model ID or generation job ID is missing.');
      this.loading.set(false);
      return;
    }

    this.watchQualityStatus();
  }

  private watchQualityStatus(): void {
    this.analysisStreamSubscription?.unsubscribe();

    this.analysisStreamSubscription = this.analysisStream
      .watch(this.dataModelId, this.jobId, 'quality')
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (status) => {
          this.analysisStatus.set(status);
          this.loading.set(false);

          if (status.status === 'COMPLETED') {
            this.actionError.set(null);
            this.loadQualityReport();
          } else if (status.status === 'FAILED') {
            this.actionError.set(
              status.error || 'Quality analysis failed. You can retry the analysis.',
            );
          }
        },
        error: (error: unknown) => {
          console.error('[FORGE][Quality Status] Stream failed:', error);
          this.loadError.set(
            'Quality analysis status could not be retrieved for this generation job.',
          );
          this.loading.set(false);
        },
      });
  }

  runQualityAnalysis(): void {
    if (!this.dataModelId || !this.jobId || this.actionLoading()) {
      return;
    }

    this.actionLoading.set(true);
    this.actionError.set(null);
    this.qualityReport.set(null);

    this.generationService
      .runGenerationQuality(this.dataModelId, this.jobId)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (status) => {
          this.analysisStatus.set(status);
          this.actionLoading.set(false);

          if (status.status === 'QUEUED' || status.status === 'RUNNING') {
            this.watchQualityStatus();
          } else if (status.status === 'COMPLETED') {
            this.loadQualityReport();
          } else if (status.status === 'FAILED') {
            this.actionError.set(
              status.error || 'Quality analysis failed. You can retry the analysis.',
            );
          }
        },
        error: (error) => {
          this.actionLoading.set(false);
          this.actionError.set(
            error?.error?.detail || 'Quality analysis could not be started. Please try again.',
          );
        },
      });
  }

  private loadQualityReport(): void {
    this.generationService
      .getGenerationQuality(this.dataModelId, this.jobId)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (response) => {
          this.qualityReport.set(response.quality);
          this.actionError.set(null);
        },
        error: () => {
          this.loadError.set(
            'Quality analysis completed, but its report could not be retrieved.',
          );
        },
      });
  }

  private metricValue(
    dimension: keyof GenerationQualityDimensions,
    metric: string,
    format?: (value: number) => string,
  ): number | string {
    const profile = this.asRecord(this.quality()?.[dimension]);
    const status = profile['measurement_status'];

    if (status === 'FAILED') return 'Failed';
    if (status === 'UNAVAILABLE') return 'Not available';
    if (status === 'INVALID_CONFIGURATION') return 'Invalid configuration';

    const value = this.numberValue(profile, metric);

    if (value === null) return 'Not available';

    return format ? format(value) : value;
  }

  private numberValue(value: unknown, key: string): number | null {
    const raw = this.asRecord(value)[key];

    if (
      raw === null ||
      raw === undefined ||
      (typeof raw === 'string' && !raw.trim())
    ) {
      return null;
    }

    const number = typeof raw === 'number' ? raw : Number(raw);
    return Number.isFinite(number) ? number : null;
  }

  private asRecord(value: unknown): Record<string, unknown> {
    return value !== null && typeof value === 'object' && !Array.isArray(value)
      ? value as Record<string, unknown>
      : {};
  }

  private flattenEvidence(
    record: Record<string, unknown>,
    prefix = '',
  ): QualityEvidenceItem[] {
    const items: QualityEvidenceItem[] = [];

    for (const [key, value] of Object.entries(record)) {
      const label = prefix
        ? `${prefix} / ${this.titleFromKey(key)}`
        : this.titleFromKey(key);

      if (value === null || value === undefined) {
        items.push({ label, value: 'Not available' });
      } else if (Array.isArray(value)) {
        items.push({
          label,
          value: value.map((item) => this.formatValue(item, key)).join(', ') || 'No recorded values',
        });
      } else if (typeof value === 'object') {
        const nested = this.asRecord(value);
        const nestedItems = this.flattenEvidence(nested, label);
        if (nestedItems.length) {
          items.push(...nestedItems);
        } else {
          items.push({ label, value: 'No recorded details' });
        }
      } else {
        items.push({ label, value: this.formatValue(value, key) });
      }
    }

    return items;
  }

  private formatValue(value: unknown, key?: string): string {
    if (value === null || value === undefined) {
      return 'Not available';
    }
    if (typeof value === 'boolean') {
      return value ? 'Yes' : 'No';
    }
    if (typeof value === 'number') {
      if (!Number.isFinite(value)) {
        return 'Not available';
      }

      const percentageMetrics = new Set([
        'fidelity_rate',
        'missing_rate',
        'category_coverage',
        'expected_probability',
        'observed_probability',
        'absolute_probability_difference',
        'maximum_absolute_probability_difference',
      ]);

      if (key && percentageMetrics.has(key)) {
        return `${(value * 100).toFixed(1)}%`;
      }

      return value.toLocaleString('en-US');
    }
    if (typeof value === 'string') {
      return value || 'Empty';
    }
    return String(value);
  }

  private titleFromKey(key: string): string {
    return key
      .replaceAll('_', ' ')
      .replace(/\b\w/g, (character) => character.toUpperCase());
  }
}
