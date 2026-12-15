/**
 * execution-context-data-model.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the ExecutionContextDataModel contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the ExecutionContextDataModel data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { ExecutionContextJob } from './execution-context-job.interface';

export interface ExecutionContextDataModel {
  data_model_id: string;
  name: string;
  jobs: ExecutionContextJob[];
}
