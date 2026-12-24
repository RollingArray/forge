"""ai_field_proposal_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the input contract for AI-assisted field authoring.

Responsibilities:
-----------------
- Identify the data model and target entity.
- Specify the create or edit authoring mode.
- Supply the user's request and optional existing field context."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.constants.ai_proposal_vocabulary import ProposalMode

class AIFieldProposalRequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    data_model_id: str = Field(min_length=1)
    regenerate: bool = False

    mode: ProposalMode
    entity_name: str = Field(min_length=1)
    request: str = Field(min_length=1)
    existing_field: dict[str, Any] | None = None
