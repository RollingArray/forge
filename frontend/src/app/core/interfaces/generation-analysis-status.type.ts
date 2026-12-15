/**
 * generation-analysis-status.type.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationAnalysisStatus type used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the permitted values or structure for GenerationAnalysisStatus.
 * - Provide a shared type contract for consuming application modules.
 * - Keep type definitions independent of runtime implementation.
 */

export type GenerationAnalysisStatus =
  | 'NOT_RUN'
  | 'QUEUED'
  | 'RUNNING'
  | 'COMPLETED'
  | 'FAILED';
