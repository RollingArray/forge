/**
 * generation-entity-completed-event.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationEntityCompletedEvent contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationEntityCompletedEvent data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationEntityCompletedEvent {
  entity_name: string;
  target_rows: number;
  generated_rows: number;
  status: 'COMPLETED';
  elapsed_seconds: number | null;
  throughput_rows_per_second: number | null;
  peak_memory_mb: number | null;
  progress: number;
}
