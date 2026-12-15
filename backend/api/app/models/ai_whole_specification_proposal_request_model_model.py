"""ai_whole_specification_proposal_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the input contract for AI-assisted whole-specification authoring.

Responsibilities:
-----------------
- Accept plain-English or tabular specification input.
- Provide the prompt to the whole-specification authoring workflow.
- Define the request boundary for specification proposal generation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

class AIWholeSpecificationProposalRequestModel(BaseModel):
    """Plain-English or tabular input for specification authoring."""

    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, max_length=20000)
