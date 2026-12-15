/**
 * generation-validation-summary-response.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationValidationSummaryResponse contract used by FORGE results workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationValidationSummaryResponse data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationValidationSummaryResponse {
  data_model_id: string;
  job_id: string;
  valid: boolean | null;
  rows_validated: number;
  expected_rows: number;
  entities_checked: number;
  relationships_checked: number;
  constraints_checked: number;
  error_count: number;
  warning_count: number;
}
