/**
 * generation-quality-summary.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationQualitySummary contract used by FORGE results workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationQualitySummary data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationQualityMetricSummary } from './generation-quality-metric-summary.interface';

export interface GenerationQualitySummary {
  data_model_id: string;
  job_id: string;
  population_fidelity: GenerationQualityMetricSummary;
  relationship_count: GenerationQualityMetricSummary;
  distribution_count: GenerationQualityMetricSummary;
  statistical_count: GenerationQualityMetricSummary;
  throughput: GenerationQualityMetricSummary;
  identity_count: GenerationQualityMetricSummary;
}
