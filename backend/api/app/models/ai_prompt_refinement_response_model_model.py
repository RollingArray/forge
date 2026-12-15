"""ai_prompt_refinement_response_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the structured result of AI prompt refinement.

Responsibilities:
-----------------
- Return the refined prompt and completeness status.
- Summarize understood requirements and assumptions.
- Expose open questions and missing requirements for user clarification."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai_prompt_refinement_question_model_model import AIPromptRefinementQuestionModel

class AIPromptRefinementResponseModel(BaseModel):
    """Structured result of refining a business description."""

    model_config = ConfigDict(extra="forbid")

    refined_prompt: str = Field(min_length=1, max_length=20000)
    completeness_status: Literal[
        "INCOMPLETE",
        "NEEDS_REVIEW",
        "READY_FOR_SPECIFICATION",
    ]
    summary: str = Field(min_length=1, max_length=4000)
    understood_requirements: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    open_questions: list[AIPromptRefinementQuestionModel] = Field(
        default_factory=list
    )
    missing_requirements: list[str] = Field(default_factory=list)
