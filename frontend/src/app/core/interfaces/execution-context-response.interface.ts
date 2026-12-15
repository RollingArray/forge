/**
 * execution-context-response.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the ExecutionContextResponse contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the ExecutionContextResponse data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { ExecutionContextDataModel } from './execution-context-data-model.interface';

export interface ExecutionContextResponse {
  data_models: ExecutionContextDataModel[];
}
