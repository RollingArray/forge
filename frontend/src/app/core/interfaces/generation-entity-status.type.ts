/**
 * generation-entity-status.type.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationEntityStatus type used by FORGE generation workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the permitted values or structure for GenerationEntityStatus.
 * - Provide a shared type contract for consuming application modules.
 * - Keep type definitions independent of runtime implementation.
 */

export type GenerationEntityStatus =
  | 'NOT_STARTED'
  | 'QUEUED'
  | 'RUNNING'
  | 'COMPLETED'
  | 'FAILED'
  | 'CANCELLED';
