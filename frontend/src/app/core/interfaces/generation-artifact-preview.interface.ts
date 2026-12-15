/**
 * generation-artifact-preview.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationArtifactPreview contract used by FORGE results workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationArtifactPreview data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationArtifactPreview {
  entity_name: string;
  filename: string;
  columns: string[];
  rows: Record<string, string | null>[];
  total_rows: number;
  preview_rows: number;
}
