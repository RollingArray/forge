/**
 * execution-context-job.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the ExecutionContextJob contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the ExecutionContextJob data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationJobStatus } from './generation-job-status.type';

export interface ExecutionContextJob {
  job_id: string;
  status: GenerationJobStatus;
  progress: number;
  total_target_rows: number;
  total_generated_rows: number;
  created_at: string;
}
