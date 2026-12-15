/**
 * generation-readiness.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationReadiness contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationReadiness data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationEntityReadiness } from './generation-entity-readiness.interface';

export interface GenerationReadiness {
  data_model_id: string;
  ready: boolean;
  entity_count: number;
  total_target_rows: number;
  generation_order: string[];
  entities: GenerationEntityReadiness[];
  warnings: string[];
  errors: string[];
  generation: Record<string, unknown>;
}
