/**
 * generation-execution-response.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationExecutionResponse contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationExecutionResponse data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationExecutionEntityResponse } from './generation-execution-entity-response.interface';
import type { GenerationJobStatus } from './generation-job-status.type';

export interface GenerationExecutionResponse {
  data_model_id: string;
  job_id: string;
  status: GenerationJobStatus;
  error: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  total_target_rows: number;
  total_generated_rows: number;
  progress: number;
  elapsed_seconds: number | null;
  peak_memory_mb: number | null;
  entities: GenerationExecutionEntityResponse[];
  throughput_rows_per_second: number | null;
}
