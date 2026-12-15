/**
 * generation-execution-entity-response.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationExecutionEntityResponse contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationExecutionEntityResponse data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationEntityStatus } from './generation-entity-status.type';

export interface GenerationExecutionEntityResponse {
  entity_name: string;
  target_rows: number;
  generated_rows: number;
  completed_chunks: number;
  total_chunks: number;
  status: GenerationEntityStatus;
  elapsed_seconds: number | null;
  throughput_rows_per_second: number | null;
  peak_memory_mb: number | null;
}
