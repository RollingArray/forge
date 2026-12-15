"""ai_proposal_activity_request_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for recording decisions on AI-generated proposals.

Responsibilities:
-----------------
- Identify the affected data model and proposal type.
- Validate accepted, regenerated, and dismissed actions.
- Require the identifier of the proposal being acted upon."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class AIProposalActivityRequestModel(BaseModel):
    """Record a user decision about an AI-generated proposal."""

    model_config = ConfigDict(extra="forbid")

    data_model_id: str = Field(min_length=1)
    proposal_type: Literal[
        "entity",
        "identity",
        "relationship",
        "foreign key",
        "constraint",
        "field",
    ]
    action: Literal["ACCEPTED", "REGENERATED", "DISMISSED"]
    proposal_id: str = Field(min_length=1)
