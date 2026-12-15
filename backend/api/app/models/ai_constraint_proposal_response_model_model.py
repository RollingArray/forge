"""ai_constraint_proposal_response_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the response contract for AI constraint authoring.

Responsibilities:
-----------------
- Report the proposal identifier and processing status.
- Provide a user-facing response message.
- Return the proposed constraint when available."""

from __future__ import annotations
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai_constraint_proposal_model_model import AIConstraintProposalModel

ConstraintProposalStatus = Literal[
    "PROPOSE",
    "CLARIFY",
    "UNSUPPORTED",
]

class AIConstraintProposalResponseModel(BaseModel):
    """Response returned by FORGE AI constraint authoring."""

    model_config = ConfigDict(extra="forbid")

    proposal_id: str = Field(min_length=1)
    status: ConstraintProposalStatus
    message: str = Field(min_length=1)
    proposal: AIConstraintProposalModel | None = None
