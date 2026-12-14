/**
 * api-loading-message.enum.ts
 * 
 * Author:
 * -------
 * Ranjoy Sen
 * 
 * Purpose:
 * --------
 * Defines user-facing loading messages for FORGE API operations.
 * 
 * Responsibilities:
 * ------------------
 * - Provide consistent messages for API loading and saving states.
 * - Describe generation, workspace, and specification operations.
 * - Centralize loading text used by the frontend.
 */

/**
 * ============================================================================
 * FORGE — Framework for Observed Rules, Generation & Engineered Data
 * ============================================================================
 *
 * File: api-loading-message.enum.ts
 * Purpose: Defines messages displayed during FORGE API operations.
 *
 * Author: Ranjoy Sen
 * Email: ranjoy.sen@collins.com
 *
 * ============================================================================
 */

export enum ApiLoadingMessage {
  LoadingAIGenerationConfiguration = 'Loading AI generation configuration...',
  SavingAIGenerationConfiguration = 'Saving AI generation configuration...',
  RestoringAIGenerationConfigurationDefaults = 'Restoring AI generation defaults...',

  LoadingWorkspace = 'Loading workspace...',
  ExportingSpecificationReplacement = 'Loading specification CSV...',
  PreviewingSpecificationReplacement = 'Previewing specification replacement...',
  ApplyingSpecificationReplacement = 'Applying specification replacement...',
  LoadingActivityFeed = 'Loading activity feed...',
  LoadingFavorites = 'Loading favorites...',
  CreatingFavorite = 'Adding favorite...',
  DeletingFavorite = 'Removing favorite...',
  CreatingDataModel = 'Creating Data Model...',
  GeneratingDataModelWithAI = 'Generating Data Model with FORGE AI...',
  GeneratingWholeSpecificationWithAI = 'Generating Data Model specification with FORGE AI...',
  RefiningSpecificationPromptWithAI = 'Refining Data Model description with FORGE AI...',
  GeneratingEntityProposalWithAI = 'Generating entity proposal with FORGE AI...',
  GeneratingSemanticPreviewWithAI = 'Generating semantic preview with FORGE AI...',
  GeneratingFieldProposalWithAI = 'Generating field proposal with FORGE AI...',
  GeneratingIdentityProposalWithAI = 'Generating identity proposal with FORGE AI...',
  GeneratingRelationshipProposalWithAI = 'Generating relationship proposal with FORGE AI...',
  GeneratingForeignKeyProposalWithAI = 'Generating foreign key proposal with FORGE AI...',
  GeneratingConstraintProposalWithAI = 'Generating constraint proposal with FORGE AI...',
  UpdatingDataModel = 'Updating Data Model...',
  DeletingDataModel = 'Deleting Data Model...',
  LoadingDataModel = 'Loading Data Model...',
  LoadingDataModels = 'Loading Data Models...',
  LoadingPopulationPlan = 'Loading population plan...',
  BuildingCandidatePopulationPlan = 'Building candidate population plan...',
  SavingPopulationPlan = 'Saving population plan...',
  SavingSpecification = 'Saving Data Model specification...',
  DownloadingGeneratedFile = 'Downloading generated file...',
  GrantingDataModelAccess = 'Granting data model access...',
  LoadingDataModelAccess = 'Loading data model access...',
  UpdatingDataModelAccess = 'Updating data model access...',
  RevokingDataModelAccess = 'Revoking data model access...',

  LoadingGenerationReadiness = 'Loading generation readiness...',
  CreatingGenerationJob = 'Creating generation job...',
  StartingGeneration = 'Starting generation...',
  PausingGeneration = 'Pausing generation...',
  LoadingGenerationJob = 'Loading generation job...',
  LoadingGenerationExecution = 'Loading generation execution...',
  LoadingGenerationValidation = 'Loading generation validation...',
  LoadingGenerationQuality = 'Loading generation quality...',
  LoadingGenerationCheckpoint = 'Loading generation checkpoint...',
  LoadingGeneratedFiles = 'Loading generated files...',
  LoadingArtifactPreview = 'Loading artifact preview...',
  LoadingGeneratedFileData = 'Loading generated file data...',
  LoadingSpecification = 'Loading Data Model specification...',
  ValidatingDataModel = 'Validating Data Model...',
  CreatingEntity = 'Adding entity to Data Model...',
  CreatingField = 'Adding field to Data Model...',
  CreatingRelationship = 'Adding relationship to Data Model...',
  UpdatingRelationship = 'Updating relationship...',
  DeletingRelationship = 'Removing relationship from Data Model...',
  CreatingConstraint = 'Adding constraint to Data Model...',
  UpdatingConstraint = 'Updating constraint...',
  DeletingConstraint = 'Removing constraint from Data Model...',
  UpdatingEntityIdentity = 'Updating entity identity...',
  UpdatingField = 'Updating field definition...',
  CreatingForeignKey = 'Adding foreign key to Data Model...',
  UpdatingForeignKey = 'Updating foreign key...',
  DeletingForeignKey = 'Removing foreign key from Data Model...',
  DeletingField = 'Removing field from Data Model...',
}
