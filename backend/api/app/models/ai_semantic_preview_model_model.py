"""ai_semantic_preview_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the response payload for an AI semantic generation preview.

Responsibilities:
-----------------
- Report the semantic preview status.
- Provide a user-facing preview message.
- Return the generated preview values."""

from __future__ import annotations
from typing import Literal

from pydantic import BaseModel, Field

SemanticPreviewStatus = Literal[
    "PROPOSE",
    "CLARIFY",
    "UNSUPPORTED",
]

class AISemanticPreviewModel(BaseModel):
    """Represents an AI semantic generation preview."""

    status: SemanticPreviewStatus
    message: str
    preview_values: list[str] = Field(default_factory=list)
