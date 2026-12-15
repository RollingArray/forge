/**
 * generation-job-status.type.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationJobStatus type used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the permitted values or structure for GenerationJobStatus.
 * - Provide a shared type contract for consuming application modules.
 * - Keep type definitions independent of runtime implementation.
 */

export type GenerationJobStatus =
  | 'PREPARING'
  | 'CREATED'
  | 'PLANNING'
  | 'QUEUED'
  | 'RUNNING'
  | 'PAUSED'
  | 'INTERRUPTED'
  | 'COMPLETED'
  | 'PARTIALLY_COMPLETED'
  | 'FAILED'
  | 'CANCELLED';
