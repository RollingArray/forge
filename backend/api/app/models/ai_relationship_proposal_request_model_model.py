"""ai_relationship_proposal_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the input contract for AI-assisted relationship authoring.

Responsibilities:
-----------------
- Identify the data model and authoring mode.
- Supply entity context and the user's request.
- Support regeneration and editing of an existing relationship."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.constants.ai_proposal_vocabulary import ProposalMode

class AIRelationshipProposalRequestModel(BaseModel):
    """Request for an AI relationship proposal."""

    model_config = ConfigDict(extra="forbid")

    data_model_id: str = Field(min_length=1)
    regenerate: bool = False

    mode: ProposalMode
    entities: list[dict[str, Any]] = Field(min_length=2)
    request: str = Field(min_length=1)
    existing_relationship: dict[str, Any] | None = None
