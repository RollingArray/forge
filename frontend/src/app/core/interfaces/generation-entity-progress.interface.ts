/**
 * generation-entity-progress.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationEntityProgress contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationEntityProgress data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationEntityStatus } from './generation-entity-status.type';

export interface GenerationEntityProgress {
  entity_name: string;
  target_rows: number;
  generated_rows: number;
  chunk_size: number;
  completed_chunks: number;
  total_chunks: number;
  status: GenerationEntityStatus;

  // Runtime telemetry returned by the generation backend.
  throughput_rows_per_second?: number | null;
  elapsed_seconds?: number | null;
  peak_memory_mb?: number | null;
}
