"""ai_semantic_preview_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the input contract for semantic field value previews.

Responsibilities:
-----------------
- Accept the field description used to guide semantic generation.
- Provide a validated request payload for preview generation.
- Keep preview requests separate from persisted generated data."""

from __future__ import annotations

from pydantic import BaseModel, Field

class AISemanticPreviewRequestModel(BaseModel):
    """Represents a request for semantic field value previews."""

    description: str = Field(min_length=1)
