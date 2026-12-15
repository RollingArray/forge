/**
 * generation-pipeline-node.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the node contract used to represent a stage in the generation pipeline.
 *
 * Responsibilities:
 * -----------------
 * - Define the node identity, display information and execution state.
 * - Provide a shared type contract for pipeline graph construction and rendering.
 * - Keep pipeline node definitions independent of UI implementation details.
 */

import type { GenerationEntityStatus } from './generation-entity-status.type';

export interface GenerationPipelineNode {
  id: string;
  entityName: string;
  targetRows: number;
  generatedRows: number;
  dependencies: string[];
  status: GenerationEntityStatus | 'NOT_STARTED';
  progress: number;
}
