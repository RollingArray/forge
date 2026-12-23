"""
File: semantic.py
Title: AI Semantic Preview API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose semantic value preview generation through the AI API.

Responsibilities:
-----------------
- Generate representative semantic field values.
- Handle semantic preview requests.
- Return structured semantic preview responses.
- Coordinate previews with the shared AI service.
"""

from fastapi import APIRouter

from app.models.ai_semantic_preview_model import (
    AISemanticPreviewModel,
    AISemanticPreviewRequestModel,
)
from . import dependencies


router = APIRouter(tags=["AI"])

@router.post(
    "/semantic/preview",
    response_model=AISemanticPreviewModel,
)
def preview_semantic_values(
    request: AISemanticPreviewRequestModel,
) -> AISemanticPreviewModel:
    """Generate representative semantic field values for preview."""

    try:
        preview = dependencies._ai_service.preview_semantic_values(
            description=request.description.strip(),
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

    return AISemanticPreviewModel(
        status=preview.status,
        message=preview.message,
        preview_values=preview.preview_values,
    )
