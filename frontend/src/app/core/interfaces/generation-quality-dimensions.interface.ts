/**
 * generation-quality-dimensions.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationQualityDimensions contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationQualityDimensions data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationQualityDimensions {
  population_fidelity: Record<string, unknown>;
  distribution_fidelity: Record<string, unknown>;
  relationship_fidelity: Record<string, unknown>;
  identity_space_utilization: Record<string, unknown>;
  statistical_fidelity: Record<string, unknown>;
  performance: Record<string, unknown>;
}
