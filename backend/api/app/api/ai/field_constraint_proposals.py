"""
File: field_constraint_proposals.py
Title: AI Field and Constraint Proposal API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose AI-assisted field and constraint proposal endpoints.

Responsibilities:
-----------------
- Generate constraint proposals for data model entities.
- Generate field proposals for data model entities.
- Coordinate proposal generation with shared AI services.
- Return structured proposal responses.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from uuid import uuid4
from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.ai_constraint_proposal_model import AIConstraintProposalRequestModel, AIConstraintProposalResponseModel
from app.models.ai_field_proposal_model import AIFieldProposalRequestModel, AIFieldProposalResponseModel
from . import dependencies
from .activities import _persist_model_studio_proposal, _record_ai_proposal_activity

router = APIRouter(tags=["AI"])

@router.post(
    "/constraints/propose",
    response_model=AIConstraintProposalResponseModel,
)
def propose_constraint(
    request: AIConstraintProposalRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIConstraintProposalResponseModel:
    """Generate an AI proposal for a FORGE field constraint."""

    if not dependencies.data_model_access_service.can_edit(
        data_model_id=request.data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        proposal = dependencies._ai_service.propose_constraint(
            mode=request.mode,
            entities=request.entities,
            request=request.request.strip(),
            existing_constraint=request.existing_constraint,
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

    response = AIConstraintProposalResponseModel(
        proposal_id=proposal_id,
        status=proposal.status,
        message=proposal.message,
        proposal=proposal.proposal,
    )
    _persist_model_studio_proposal(
        proposal_id=proposal_id,
        owner_user_id=user.user_id,
        proposal_type="constraint",
        data_model_id=request.data_model_id,
        response=response,
    )
    _record_ai_proposal_activity(
        user=user,
        proposal_id=proposal_id,
        data_model_id=request.data_model_id,
        proposal_type="constraint",
        regenerated=request.regenerate,
    )
    return response


@router.post(
    "/fields/propose",
    response_model=AIFieldProposalResponseModel,
)
def propose_field(
    request: AIFieldProposalRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIFieldProposalResponseModel:
    """Generate an AI proposal for a FORGE field definition."""

    if not dependencies.data_model_access_service.can_edit(
        data_model_id=request.data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        proposal = dependencies._ai_service.propose_field(
            mode=request.mode,
            entity_name=request.entity_name.strip(),
            request=request.request.strip(),
            existing_field=request.existing_field,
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

    response = AIFieldProposalResponseModel(
        proposal_id=proposal_id,
        status=proposal.status,
        message=proposal.message,
        proposal=proposal.proposal,
    )
    _persist_model_studio_proposal(
        proposal_id=proposal_id,
        owner_user_id=user.user_id,
        proposal_type="field",
        data_model_id=request.data_model_id,
        response=response,
    )
    _record_ai_proposal_activity(
        user=user,
        proposal_id=proposal_id,
        data_model_id=request.data_model_id,
        proposal_type="field",
        regenerated=request.regenerate,
    )
    return response
