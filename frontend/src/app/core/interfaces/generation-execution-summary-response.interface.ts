/**
 * generation-execution-summary-response.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationExecutionSummaryResponse contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationExecutionSummaryResponse data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationJobStatus } from './generation-job-status.type';

export interface GenerationExecutionSummaryResponse {
  data_model_id: string;
  job_id: string;
  status: GenerationJobStatus;
  total_target_rows: number;
  total_generated_rows: number;
  elapsed_seconds: number | null;
  peak_memory_mb: number | null;
  entity_count: number;
  completed_entity_count: number;
  failed_entity_count: number;
  throughput_rows_per_second: number | null;
}
