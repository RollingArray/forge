/**
 * generation-quality-profile.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationQualityProfile contract used by FORGE results workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationQualityProfile data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationQualityProfile {
  population_fidelity: Record<string, unknown>;
  distribution_fidelity: Record<string, unknown>;
  relationship_fidelity: Record<string, unknown>;
  identity_space_utilization: Record<string, unknown>;
  statistical_fidelity: Record<string, unknown>;
  performance: Record<string, unknown>;
  validation: Record<string, unknown>;
}
