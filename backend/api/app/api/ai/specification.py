"""
File: specification.py
Title: AI Whole Specification Proposal API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose AI-assisted whole specification proposal generation.

Responsibilities:
-----------------
- Generate canonical specification proposals from business prompts.
- Validate proposed specifications deterministically.
- Record successful specification proposal activity.
- Return proposal assumptions, findings, and recommendations.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.constants.activity import ActivityType
from app.constants.ai_proposal_vocabulary import PROPOSAL_STATUS_PROPOSE
from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.ai_whole_specification_proposal_model import (
    AIWholeSpecificationProposalRequestModel,
    AIWholeSpecificationProposalResponseModel,
)
from app.repositories.json_specification_repository import (
    FORGE_VERSION,
    FORGE_VOCABULARY_VERSION,
)
from . import dependencies


router = APIRouter(tags=["AI"])

@router.post(
    "/specifications/propose",
    response_model=AIWholeSpecificationProposalResponseModel,
)
def propose_whole_specification(
    request: AIWholeSpecificationProposalRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIWholeSpecificationProposalResponseModel:
    """Propose and validate a canonical specification without saving it."""

    try:
        proposal = dependencies._ai_service.propose_whole_specification(
            prompt=request.prompt.strip(),
            canonical_version=FORGE_VERSION,
            vocabulary_version=FORGE_VOCABULARY_VERSION,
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

    validation: dict[str, object] = {
        "can_continue": False,
        "findings": [],
    }

    if (
        proposal.status == PROPOSAL_STATUS_PROPOSE
        and proposal.specification is not None
    ):
        validation = dependencies._specification_validation_service.validate(
            proposal.specification,
        )

    # A successfully produced candidate remains a proposal even when
    # deterministic validation finds errors. The validation payload carries
    # readiness; save and generation workflows enforce their own gates.
    response_message = proposal.message

    if (
        proposal.status == PROPOSAL_STATUS_PROPOSE
        and proposal.specification is not None
        and not validation.get("can_continue", False)
    ):
        response_message = (
            f"{proposal.message} The proposed specification needs correction "
            "before it can proceed. Review the deterministic validation findings."
        )

    if (
        proposal.status == PROPOSAL_STATUS_PROPOSE
        and proposal.specification is not None
    ):
        specification = proposal.specification
        entities = specification.get("entities", [])
        fields_count = sum(
            len(entity.get("fields", []))
            for entity in entities
            if isinstance(entity, dict)
            and isinstance(entity.get("fields", []), list)
        )

        try:
            dependencies.activity_service.record(
                owner_user_id=user.user_id,
                actor_user_id=user.user_id,
                activity_type=ActivityType.AI_PROPOSAL_GENERATED,
                title="AI specification proposal generated",
                description="FORGE AI generated a whole-specification proposal.",
                metadata={
                    "operation": "GENERATE_WHOLE_SPECIFICATION_PROPOSAL",
                    "proposal_type": "specification",
                    "outcome": "GENERATED",
                    "validation_can_continue": validation.get(
                        "can_continue", False
                    ),
                    "validation_errors": validation.get("errors", 0),
                    "validation_warnings": validation.get("warnings", 0),
                    "validation_passed": validation.get("passed", 0),
                    "entities": len(entities),
                    "fields": fields_count,
                    "relationships": len(specification.get("relationships", [])),
                    "foreign_keys": len(specification.get("foreign_keys", [])),
                    "constraints": len(specification.get("constraints", [])),
                },
            )
        except Exception:
            # Activity telemetry must not interfere with specification authoring.
            pass

    return AIWholeSpecificationProposalResponseModel(
        status=proposal.status,
        message=response_message,
        specification=proposal.specification,
        assumptions=proposal.assumptions,
        clarification_questions=proposal.clarification_questions,
        reasoning=proposal.reasoning,
        validation=validation,
        recommendations=proposal.recommendations,
        decision_items=proposal.decision_items,
    )
