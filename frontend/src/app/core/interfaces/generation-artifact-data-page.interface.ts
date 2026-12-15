/**
 * generation-artifact-data-page.interface.ts
 *
 * Author:
 * -------
 * Ranjoy Sen
 *
 * Purpose:
 * --------
 * Defines the GenerationArtifactDataPage contract used by FORGE results workflows.
 *
 * Responsibilities:
 * -----------------
 * - Define the GenerationArtifactDataPage data structure.
 * - Maintain the contract shared by consuming application modules.
 * - Keep the contract independent of component implementation details.
 */

export interface GenerationArtifactDataPage {
  entity_name: string;
  filename: string;
  columns: string[];
  rows: Record<string, string | null>[];
  total_rows: number;
  offset: number;
  limit: number;
  search: string;
}
