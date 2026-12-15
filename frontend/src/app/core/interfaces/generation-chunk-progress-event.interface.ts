/**
 * generation-chunk-progress-event.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationChunkProgressEvent contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationChunkProgressEvent data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationChunkProgressEvent {
  entity_name: string;
  chunk_number: number;
  chunk_generated_rows: number;
  chunk_target_rows: number;
}
