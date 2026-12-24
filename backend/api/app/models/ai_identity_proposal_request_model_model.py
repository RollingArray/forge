"""ai_identity_proposal_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the input contract for AI-assisted entity identity authoring.

Responsibilities:
-----------------
- Identify the data model and target entity.
- Supply field context and the user's request.
- Support create and edit modes with optional existing identity context."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.constants.ai_proposal_vocabulary import ProposalMode

class AIIdentityProposalRequestModel(BaseModel):
    """Request for an AI identity proposal."""

    model_config = ConfigDict(extra="forbid")

    data_model_id: str = Field(min_length=1)
    regenerate: bool = False

    mode: ProposalMode
    entity_name: str = Field(min_length=1)
    fields: list[dict[str, Any]] = Field(min_length=1)
    request: str = Field(min_length=1)
    existing_identity: dict[str, Any] | None = None
