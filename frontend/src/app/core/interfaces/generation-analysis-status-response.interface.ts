/**
 * generation-analysis-status-response.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationAnalysisStatusResponse contract used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationAnalysisStatusResponse data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

import type { GenerationAnalysisProgress } from './generation-analysis-progress.interface';
import type { GenerationAnalysisStatus } from './generation-analysis-status.type';

export interface GenerationAnalysisStatusResponse {
  data_model_id: string;
  job_id: string;
  analysis_type: 'validation' | 'quality';
  status: GenerationAnalysisStatus;
  run_id: string | null;
  attempt_count: number;
  queued_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  error: string | null;
  progress: GenerationAnalysisProgress | null;
}
