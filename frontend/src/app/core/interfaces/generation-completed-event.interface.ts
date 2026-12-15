/**
 * generation-completed-event.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationCompletedEvent contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationCompletedEvent data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationJobStatus } from './generation-job-status.type';

export interface GenerationCompletedEvent {
  job_id: string;
  status: GenerationJobStatus;
  generated_rows: number;
  expected_rows: number;
  elapsed_seconds: number | null;
  throughput_rows_per_second: number | null;
  peak_memory_mb: number | null;
  valid: boolean;
  error_count: number;
  progress: number;
}
