/**
 * generation-quality-response.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationQualityResponse contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationQualityResponse data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationQualityDimensions } from './generation-quality-dimensions.interface';

export interface GenerationQualityResponse {
  data_model_id: string;
  job_id: string;
  quality: GenerationQualityDimensions | null;
}
