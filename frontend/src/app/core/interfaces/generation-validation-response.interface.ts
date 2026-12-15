/**
 * generation-validation-response.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationValidationResponse contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationValidationResponse data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationValidationSummary } from './generation-validation-summary.interface';

export interface GenerationValidationResponse {
  data_model_id: string;
  job_id: string;
  validation:
    | GenerationValidationSummary
    | null;
}
