"""
File: refinement.py
Title: AI Specification Prompt Refinement API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose AI-assisted refinement of specification authoring prompts.

Responsibilities:
-----------------
- Refine business descriptions into structured prompts.
- Identify understood and missing requirements.
- Return assumptions and clarification questions.
- Provide prompt refinement without persisting specifications.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.authentication_dependency import get_authenticated_user

from app.interfaces.auth_user import AuthUser
from app.models.ai_prompt_refinement_model import (
    AIPromptRefinementRequestModel,
    AIPromptRefinementResponseModel,
    AIPromptRefinementQuestionModel,
)
from . import dependencies


router = APIRouter(tags=["AI"])

@router.post(
    "/specifications/refine-prompt",
    response_model=AIPromptRefinementResponseModel,
)
def refine_specification_prompt(
    request: AIPromptRefinementRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIPromptRefinementResponseModel:
    """Refine a business description without creating or saving a specification."""

    del user  # Authentication is required; this operation does not persist data.

    try:
        refinement = dependencies._ai_service.refine_specification_prompt(
            prompt=request.prompt.strip(),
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

    return AIPromptRefinementResponseModel(
        refined_prompt=refinement.refined_prompt,
        completeness_status=refinement.completeness_status,
        summary=refinement.summary,
        understood_requirements=refinement.understood_requirements,
        assumptions=refinement.assumptions,
        open_questions=[
            AIPromptRefinementQuestionModel(
                id=question.id,
                question=question.question,
                answer_type=question.answer_type,
                options=question.options,
                suggested_answer=question.suggested_answer,
                recommendation_rationale=question.recommendation_rationale,
                required=question.required,
            )
            for question in refinement.open_questions
        ],
        missing_requirements=refinement.missing_requirements,
    )
