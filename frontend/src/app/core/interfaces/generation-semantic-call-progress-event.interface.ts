/**
 * generation-semantic-call-progress-event.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationSemanticCallProgressEvent contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationSemanticCallProgressEvent data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationSemanticCallProgressEvent {
  entity_name: string;
  field_name: string;
  status: 'STARTED' | 'COMPLETED';
  attempt_number: number;
  max_attempts: number;
  call_number: number;
  requested_count: number;
  returned_count?: number;
  new_unique_count?: number;
  duplicate_count?: number;
  total_count: number;
  total_unique_count: number;
  elapsed_seconds?: number;
  refill: boolean;
  chunk_number?: number;
}
