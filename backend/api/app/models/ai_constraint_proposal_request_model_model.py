"""ai_constraint_proposal_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the input contract for AI-assisted constraint authoring.

Responsibilities:
-----------------
- Identify the data model and authoring mode.
- Supply entity context and the user's natural-language request.
- Support regeneration and editing of an existing constraint."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.constants.ai_proposal_vocabulary import ProposalMode

class AIConstraintProposalRequestModel(BaseModel):
    """Request for an AI constraint proposal."""

    model_config = ConfigDict(extra="forbid")

    data_model_id: str = Field(min_length=1)
    regenerate: bool = False

    mode: ProposalMode
    entities: list[dict[str, Any]] = Field(min_length=1)
    request: str = Field(min_length=1)
    existing_constraint: dict[str, Any] | None = None
