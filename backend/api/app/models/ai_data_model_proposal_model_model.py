"""ai_data_model_proposal_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines a structured AI-generated FORGE Data Model proposal.

Responsibilities:
-----------------
- Represent the proposed data model name and description.
- Provide suggested tags for the proposed model.
- Carry the proposal identifier and AI reasoning."""

from __future__ import annotations

from pydantic import BaseModel, Field

class AIDataModelProposalModel(BaseModel):
    """Structured AI proposal for a FORGE Data Model."""

    proposal_id: str = Field(min_length=1)
    name: str
    description: str
    suggested_tags: list[str]
    reasoning: str
