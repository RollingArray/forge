/**
 * generation-job-response.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationJobResponse contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationJobResponse data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationEntityProgress } from './generation-entity-progress.interface';
import type { GenerationJobStatus } from './generation-job-status.type';

export interface GenerationJobResponse {
  data_model_id: string;
  job_id: string;
  status: GenerationJobStatus;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  total_target_rows: number;
  total_generated_rows: number;
  progress: number;
  elapsed_seconds: number | null;
  peak_memory_mb: number | null;
  entities: GenerationEntityProgress[];
  error: string | null;
  throughput_rows_per_second: number | null;
}
