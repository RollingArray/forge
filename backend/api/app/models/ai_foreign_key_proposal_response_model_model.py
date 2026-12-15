"""ai_foreign_key_proposal_response_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the response contract for AI foreign-key authoring.

Responsibilities:
-----------------
- Report the proposal identifier and processing status.
- Provide a user-facing response message.
- Return the proposed foreign-key mapping when available."""

from __future__ import annotations
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai_foreign_key_proposal_model_model import AIForeignKeyProposalModel

ForeignKeyProposalStatus = Literal[
    "PROPOSE",
    "CLARIFY",
    "UNSUPPORTED",
]

class AIForeignKeyProposalResponseModel(BaseModel):
    """Response returned by FORGE AI foreign-key authoring."""

    model_config = ConfigDict(extra="forbid")

    proposal_id: str = Field(min_length=1)
    status: ForeignKeyProposalStatus
    message: str = Field(min_length=1)
    proposal: AIForeignKeyProposalModel | None = None
