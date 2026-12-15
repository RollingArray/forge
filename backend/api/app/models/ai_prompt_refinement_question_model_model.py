"""ai_prompt_refinement_question_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines a clarification question used during prompt refinement.

Responsibilities:
-----------------
- Represent the question identifier and question text.
- Specify the expected answer type and available options.
- Carry optional suggested answers, rationale, and required status."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

class AIPromptRefinementQuestionModel(BaseModel):
    """A targeted question to resolve an ambiguity or missing requirement."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    question: str = Field(min_length=1, max_length=2000)
    answer_type: Literal[
        "yes_no",
        "integer",
        "decimal",
        "text",
        "field",
        "operator",
        "choice",
    ]
    options: list[str] = Field(default_factory=list, max_length=50)
    suggested_answer: str | None = Field(default=None, max_length=2000)
    recommendation_rationale: str | None = Field(default=None, max_length=1000)
    required: bool
