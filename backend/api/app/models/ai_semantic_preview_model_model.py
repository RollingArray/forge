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

from pydantic import BaseModel, Field

from app.constants.ai_proposal_vocabulary import ProposalStatus

SemanticPreviewStatus = ProposalStatus


class AISemanticPreviewModel(BaseModel):
    """Represents an AI semantic generation preview."""

    status: SemanticPreviewStatus
    message: str
    preview_values: list[str] = Field(default_factory=list)
