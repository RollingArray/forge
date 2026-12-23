"""
File: data_model.py
Title: AI Data Model Proposal API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose AI-assisted data model proposal generation.

Responsibilities:
-----------------
- Generate data model proposals from user prompts.
- Persist generated proposal results.
- Record proposal generation activity.
- Coordinate proposal generation with shared AI services.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from uuid import uuid4
from pydantic import BaseModel
from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.ai_capability_model import AICapabilityModel
from app.models.ai_data_model_proposal_activity_request_model import (
    AIDataModelProposalActivityRequestModel,
)
from app.models.ai_proposal_activity_request_model import (
    AIProposalActivityRequestModel,
)
from app.models.ai_constraint_proposal_model import (
    AIConstraintProposalRequestModel,
    AIConstraintProposalResponseModel,
)
from app.models.ai_foreign_key_proposal_model import (
    AIForeignKeyProposalRequestModel,
    AIForeignKeyProposalResponseModel,
)
from app.models.ai_field_proposal_model import (
    AIFieldProposalRequestModel,
    AIFieldProposalResponseModel,
)
from app.models.ai_entity_proposal_model import (
    AIEntityProposalModel,
    AIEntityProposalRequestModel,
)
from app.models.ai_identity_proposal_model import (
    AIIdentityProposalRequestModel,
    AIIdentityProposalResponseModel,
)
from app.models.ai_relationship_proposal_model import (
    AIRelationshipProposalRequestModel,
    AIRelationshipProposalResponseModel,
)
from app.models.ai_data_model_proposal_model import (
    AIDataModelProposalModel,
    AIDataModelSuggestionRequestModel,
)
from app.models.ai_whole_specification_proposal_model import (
    AIWholeSpecificationProposalRequestModel,
    AIWholeSpecificationProposalResponseModel,
)
from app.models.ai_prompt_refinement_model import (
    AIPromptRefinementRequestModel,
    AIPromptRefinementResponseModel,
    AIPromptRefinementQuestionModel,
)
from app.models.ai_semantic_preview_model import (
    AISemanticPreviewModel,
    AISemanticPreviewRequestModel,
)
from app.repositories.json_specification_repository import (
    FORGE_VERSION,
    FORGE_VOCABULARY_VERSION,
)
from app.constants.activity import ActivityType
from . import dependencies

router = APIRouter(tags=["AI"])

@router.post(
    "/data-models/suggest",
    response_model=AIDataModelProposalModel,
)
def suggest_data_model(
    request: AIDataModelSuggestionRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIDataModelProposalModel:
    """Generate an AI proposal for a new FORGE Data Model."""

    try:
        proposal = dependencies._ai_service.suggest_data_model(
            prompt=request.prompt.strip(),
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    proposal_id = uuid4().hex

    response = AIDataModelProposalModel(
        proposal_id=proposal_id,
        name=proposal.name,
        description=proposal.description,
        suggested_tags=proposal.suggested_tags,
        reasoning=proposal.reasoning,
    )

    try:
        dependencies.ai_proposal_repository.create(
            proposal_id=proposal_id,
            owner_user_id=user.user_id,
            proposal_type="data_model",
            payload=response.model_dump(mode="json"),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to persist the AI data model proposal.",
        ) from exc

    try:
        dependencies.activity_service.record(
            owner_user_id=user.user_id,
            actor_user_id=user.user_id,
            activity_type=(
                ActivityType.AI_PROPOSAL_REGENERATED
                if request.regenerate
                else ActivityType.AI_PROPOSAL_GENERATED
            ),
            title=(
                "AI data model proposal regenerated"
                if request.regenerate
                else "AI data model proposal generated"
            ),
            description=(
                "FORGE AI regenerated a data model proposal."
                if request.regenerate
                else "FORGE AI generated a data model proposal."
            ),
            metadata={
                "operation": (
                    "REGENERATE_AI_PROPOSAL"
                    if request.regenerate
                    else "GENERATE_AI_PROPOSAL"
                ),
                "proposal_type": "data model",
                "proposal_id": proposal_id,
                "outcome": ("REGENERATED" if request.regenerate else "GENERATED"),
            },
        )
    except Exception:
        # Activity telemetry must not turn a successful AI response into a failure.
        pass

    return response
