"""ai_data_model_proposal_activity_request_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for recording acceptance of an AI Data Model proposal.

Responsibilities:
-----------------
- Validate the proposal acceptance action.
- Require the identifier of the accepted proposal.
- Reject fields not defined by the request contract."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class AIDataModelProposalActivityRequestModel(BaseModel):
    """Record acceptance of a workspace-level AI Data Model proposal."""

    model_config = ConfigDict(extra="forbid")

    action: Literal["ACCEPTED"]
    proposal_id: str = Field(min_length=1)
