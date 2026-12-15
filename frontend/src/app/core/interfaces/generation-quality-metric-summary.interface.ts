/**
 * generation-quality-metric-summary.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationQualityMetricSummary contract used by FORGE results workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationQualityMetricSummary data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationQualityMetricSummary {
  value: number | null;
  measurement_status: string;
}
