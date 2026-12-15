/**
 * generation-artifact.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationArtifact contract used by FORGE results workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationArtifact data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationArtifact {
  entity_name: string;
  filename: string;
  rows: number;
  size_bytes: number;
}
