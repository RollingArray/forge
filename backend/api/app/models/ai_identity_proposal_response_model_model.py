"""ai_identity_proposal_response_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the response contract for AI identity authoring.

Responsibilities:
-----------------
- Report the proposal identifier and processing status.
- Provide a user-facing response message.
- Return the proposed entity identity when available."""

from __future__ import annotations
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai_identity_proposal_model_model import AIIdentityProposalModel

IdentityProposalStatus = Literal[
    "PROPOSE",
    "CLARIFY",
    "UNSUPPORTED",
]

class AIIdentityProposalResponseModel(BaseModel):
    """Response returned by FORGE AI identity authoring."""

    model_config = ConfigDict(extra="forbid")

    proposal_id: str = Field(min_length=1)
    status: IdentityProposalStatus
    message: str = Field(min_length=1)
    proposal: AIIdentityProposalModel | None = None
