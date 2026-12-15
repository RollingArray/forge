"""ai_whole_specification_proposal_response_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the reviewable result of AI whole-specification authoring.

Responsibilities:
-----------------
- Return the proposed specification and authoring status.
- Expose assumptions, clarification questions, and reasoning.
- Include validation findings, recommendations, and decision items."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

class AIWholeSpecificationProposalResponseModel(BaseModel):
    """Reviewable specification proposal and deterministic findings."""

    model_config = ConfigDict(extra="forbid")

    status: str
    message: str
    specification: dict[str, Any] | None
    assumptions: list[str]
    clarification_questions: list[str]
    reasoning: str
    validation: dict[str, Any]
    recommendations: list[dict[str, Any]] = Field(default_factory=list)
    decision_items: list[dict[str, Any]] = Field(default_factory=list)
