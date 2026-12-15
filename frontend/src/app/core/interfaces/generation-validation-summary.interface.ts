/**
 * generation-validation-summary.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationValidationSummary contract used by FORGE results workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationValidationSummary data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationValidationSummary {
  valid: boolean;
  entity_count: number;
  expected_rows: number;
  generated_rows: number;
  error_count: number;
  errors: string[];
  warnings: string[];
  evidence: Record<string, unknown>;
}
