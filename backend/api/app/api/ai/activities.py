"""
File: activities.py
Title: AI Proposal Activity API

Author:
-------
Ranjoy Sen

Purpose:
--------
Handle activity recording and persistence for AI-generated proposals.

Responsibilities:
-----------------
- Persist Model Studio proposal records.
- Record AI proposal activity in workspaces.
- Record data model proposal activity.
- Provide shared activity helpers to AI API modules.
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

def _persist_model_studio_proposal(
    *,
    proposal_id: str,
    owner_user_id: str,
    proposal_type: str,
    data_model_id: str,
    response: BaseModel,
) -> None:
    """Persist a complete Model Studio proposal response."""

    try:
        dependencies.ai_proposal_repository.create(
            proposal_id=proposal_id,
            owner_user_id=owner_user_id,
            proposal_type=proposal_type,
            data_model_id=data_model_id,
            payload=response.model_dump(mode="json"),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to persist the AI proposal.",
        ) from exc


def _record_ai_proposal_activity(
    user: AuthUser,
    data_model_id: str,
    proposal_type: str,
    proposal_id: str,
    regenerated: bool = False,
) -> None:
    """Persist a successfully generated AI proposal in workspace activity."""

    data_model = dependencies.data_model_repository.get_by_id_any(
        data_model_id=data_model_id,
    )

    if data_model is None:
        return

    try:
        dependencies.activity_service.record(
            owner_user_id=data_model.owner_user_id,
            actor_user_id=user.user_id,
            activity_type=(
                ActivityType.AI_PROPOSAL_REGENERATED
                if regenerated
                else ActivityType.AI_PROPOSAL_GENERATED
            ),
            title=(
                f"AI regenerated {proposal_type} proposal"
                if regenerated
                else f"AI generated {proposal_type} proposal"
            ),
            description=(
                f"FORGE AI regenerated a {proposal_type} proposal."
                if regenerated
                else f"FORGE AI generated a {proposal_type} proposal."
            ),
            data_model_id=data_model_id,
            metadata={
                "operation": (
                    "REGENERATE_AI_PROPOSAL" if regenerated else "GENERATE_AI_PROPOSAL"
                ),
                "proposal_type": proposal_type,
                "proposal_id": proposal_id,
                "outcome": ("REGENERATED" if regenerated else "GENERATED"),
            },
        )
    except Exception:
        # Activity telemetry must not turn a successful AI response into a failure.
        return


@router.post("/proposals/activity", status_code=status.HTTP_204_NO_CONTENT)

def record_ai_proposal_activity(
    request: AIProposalActivityRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> None:
    """Record an authenticated user decision for an AI proposal."""

    if not dependencies.data_model_access_service.can_edit(
        data_model_id=request.data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    data_model = dependencies.data_model_repository.get_by_id_any(
        data_model_id=request.data_model_id,
    )
    if data_model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    activity_type = {
        "ACCEPTED": ActivityType.AI_PROPOSAL_ACCEPTED,
        "REGENERATED": ActivityType.AI_PROPOSAL_REGENERATED,
        "DISMISSED": ActivityType.AI_PROPOSAL_DISMISSED,
    }[request.action]

    try:
        dependencies.activity_service.record(
            owner_user_id=data_model.owner_user_id,
            actor_user_id=user.user_id,
            activity_type=activity_type,
            title=f"AI {request.action.lower()} {request.proposal_type} proposal",
            description=(
                f"User {request.action.lower()} an AI "
                f"{request.proposal_type} proposal."
            ),
            data_model_id=request.data_model_id,
            metadata={
                "operation": {
                    "ACCEPTED": "ACCEPT_AI_PROPOSAL",
                    "REGENERATED": "REGENERATE_AI_PROPOSAL",
                    "DISMISSED": "DISMISS_AI_PROPOSAL",
                }[request.action],
                "proposal_type": request.proposal_type,
                "proposal_id": request.proposal_id,
                "outcome": request.action,
            },
        )
    except Exception:
        # Telemetry must not interfere with the user's model-studio workflow.
        return


@router.post(
    "/data-models/proposals/activity",
    status_code=status.HTTP_204_NO_CONTENT,
)

def record_data_model_proposal_activity(
    request: AIDataModelProposalActivityRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> None:
    """Record that the user chose to use a new Data Model proposal."""

    try:
        dependencies.activity_service.record(
            owner_user_id=user.user_id,
            actor_user_id=user.user_id,
            activity_type=ActivityType.AI_PROPOSAL_ACCEPTED,
            title="AI data model proposal accepted",
            description="Used an AI-generated data model proposal.",
            metadata={
                "operation": "ACCEPT_AI_PROPOSAL",
                "proposal_type": "data model",
                "proposal_id": request.proposal_id,
                "outcome": "ACCEPTED",
            },
        )
    except Exception:
        # Activity telemetry must not interfere with proposal use.
        return
