"""
File: proposals.py
Title: AI Schema Proposal API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose AI-assisted schema proposal endpoints.

Responsibilities:
-----------------
- Generate entity and identity proposals.
- Generate relationship and foreign key proposals.
- Generate constraint and field proposals.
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

from .activities import (
    router as activities_router,
    _persist_model_studio_proposal,
    _record_ai_proposal_activity,
    record_ai_proposal_activity,
    record_data_model_proposal_activity,
)

router = APIRouter(tags=["AI"])

@router.post(
    "/entities/propose",
    response_model=AIEntityProposalModel,
)
def propose_entity(
    request: AIEntityProposalRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIEntityProposalModel:
    """Generate an entity proposal for user review without saving it."""

    if not dependencies.data_model_access_service.can_edit(
        data_model_id=request.data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        proposal = dependencies._ai_service.propose_entity(prompt=request.prompt)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    proposal_id = uuid4().hex

    response = AIEntityProposalModel(
        proposal_id=proposal_id,
        name=proposal.name,
        description=proposal.description,
        population=proposal.population,
        reasoning=proposal.reasoning,
    )
    _persist_model_studio_proposal(
        proposal_id=proposal_id,
        owner_user_id=user.user_id,
        proposal_type="entity",
        data_model_id=request.data_model_id,
        response=response,
    )
    _record_ai_proposal_activity(
        user=user,
        proposal_id=proposal_id,
        data_model_id=request.data_model_id,
        proposal_type="entity",
        regenerated=request.regenerate,
    )
    return response


@router.post(
    "/identity/propose",
    response_model=AIIdentityProposalResponseModel,
)
def propose_identity(
    request: AIIdentityProposalRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIIdentityProposalResponseModel:
    """Generate an AI proposal for a FORGE entity identity."""

    if not dependencies.data_model_access_service.can_edit(
        data_model_id=request.data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        proposal = dependencies._ai_service.propose_identity(
            mode=request.mode,
            entity_name=request.entity_name.strip(),
            fields=request.fields,
            request=request.request.strip(),
            existing_identity=request.existing_identity,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    proposal_id = uuid4().hex

    response = AIIdentityProposalResponseModel(
        proposal_id=proposal_id,
        status=proposal.status,
        message=proposal.message,
        proposal=proposal.proposal,
    )
    _persist_model_studio_proposal(
        proposal_id=proposal_id,
        owner_user_id=user.user_id,
        proposal_type="identity",
        data_model_id=request.data_model_id,
        response=response,
    )
    _record_ai_proposal_activity(
        user=user,
        proposal_id=proposal_id,
        data_model_id=request.data_model_id,
        proposal_type="identity",
        regenerated=request.regenerate,
    )
    return response


@router.post(
    "/relationships/propose",
    response_model=AIRelationshipProposalResponseModel,
)
def propose_relationship(
    request: AIRelationshipProposalRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIRelationshipProposalResponseModel:
    """Generate an AI proposal for a FORGE relationship."""

    if not dependencies.data_model_access_service.can_edit(
        data_model_id=request.data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        proposal = dependencies._ai_service.propose_relationship(
            mode=request.mode,
            entities=request.entities,
            request=request.request.strip(),
            existing_relationship=request.existing_relationship,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    proposal_id = uuid4().hex

    response = AIRelationshipProposalResponseModel(
        proposal_id=proposal_id,
        status=proposal.status,
        message=proposal.message,
        proposal=proposal.proposal,
    )
    _persist_model_studio_proposal(
        proposal_id=proposal_id,
        owner_user_id=user.user_id,
        proposal_type="relationship",
        data_model_id=request.data_model_id,
        response=response,
    )
    _record_ai_proposal_activity(
        user=user,
        proposal_id=proposal_id,
        data_model_id=request.data_model_id,
        proposal_type="relationship",
        regenerated=request.regenerate,
    )
    return response


@router.post(
    "/foreign-keys/propose",
    response_model=AIForeignKeyProposalResponseModel,
)
def propose_foreign_key(
    request: AIForeignKeyProposalRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIForeignKeyProposalResponseModel:
    """Generate an AI proposal for a FORGE foreign key."""

    if not dependencies.data_model_access_service.can_edit(
        data_model_id=request.data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        proposal = dependencies._ai_service.propose_foreign_key(
            mode=request.mode,
            entities=request.entities,
            request=request.request.strip(),
            existing_foreign_key=request.existing_foreign_key,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    proposal_id = uuid4().hex

    response = AIForeignKeyProposalResponseModel(
        proposal_id=proposal_id,
        status=proposal.status,
        message=proposal.message,
        proposal=proposal.proposal,
    )
    _persist_model_studio_proposal(
        proposal_id=proposal_id,
        owner_user_id=user.user_id,
        proposal_type="foreign key",
        data_model_id=request.data_model_id,
        response=response,
    )
    _record_ai_proposal_activity(
        user=user,
        proposal_id=proposal_id,
        data_model_id=request.data_model_id,
        proposal_type="foreign key",
        regenerated=request.regenerate,
    )
    return response
