/**
 * generation-chunk-committed-event.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationChunkCommittedEvent contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationChunkCommittedEvent data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationChunkCommittedEvent {
  entity_name: string;
  chunk_number: number;
  total_chunks: number;
  generated_rows: number;
  entity_generated_rows: number;
  entity_target_rows: number;
  entity_progress: number;
  progress: number;
  checkpoint_updated_at: string;
}
