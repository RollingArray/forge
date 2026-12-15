"""ai_identity_proposal_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the identity proposed for a FORGE entity.

Responsibilities:
-----------------
- Represent the fields participating in the proposed identity.
- Provide a typed identity component for AI authoring responses.
- Keep identity proposals separate from persisted specification data."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

class AIIdentityProposalModel(BaseModel):
    """Proposed entity identity."""

    model_config = ConfigDict(extra="forbid")

    fields: list[str] = Field(
        min_length=1,
    )
