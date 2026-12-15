"""ai_relationship_proposal_response_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the response contract for AI relationship authoring.

Responsibilities:
-----------------
- Report the proposal identifier and processing status.
- Provide a user-facing response message.
- Return the proposed relationship when available."""

from __future__ import annotations
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai_relationship_proposal_model_model import AIRelationshipProposalModel

RelationshipProposalStatus = Literal[
    "PROPOSE",
    "CLARIFY",
    "UNSUPPORTED",
]

class AIRelationshipProposalResponseModel(BaseModel):
    """Response returned by FORGE AI relationship authoring."""

    model_config = ConfigDict(extra="forbid")

    proposal_id: str = Field(min_length=1)
    status: RelationshipProposalStatus
    message: str = Field(min_length=1)
    proposal: AIRelationshipProposalModel | None = None
