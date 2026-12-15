/**
 * generation-analysis-progress.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationAnalysisProgress contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationAnalysisProgress data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationAnalysisProgress {
  stage: string;
  status: 'STARTED' | 'PROGRESS' | 'COMPLETED' | 'FAILED';
  message: string;
  entity: string | null;
  completed: number | null;
  total: number | null;
  unit: string | null;
  updated_at: string;
}
