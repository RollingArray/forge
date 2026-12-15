/**
 * generation-entity-readiness.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationEntityReadiness contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationEntityReadiness data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationEntityReadiness {
  entity_name: string;
  target_rows: number;
  generation_order: number;
  dependencies: string[];
}
