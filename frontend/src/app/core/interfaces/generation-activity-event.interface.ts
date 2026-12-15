/**
 * generation-activity-event.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationActivityEvent contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationActivityEvent data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationActivityEvent {
  sequence: number;
  timestamp: string;
  entity_name?: string;
  stage: string;
  status: string;
  field_name?: string;
  chunk_number?: number;
  call_number?: number;
  requested_count?: number;
  generated_rows?: number;
  elapsed_seconds?: number;
  throughput_rows_per_second?: number;
  peak_memory_mb?: number;
}
