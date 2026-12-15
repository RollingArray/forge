"""ai_prompt_refinement_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the input contract for refining a business description.

Responsibilities:
-----------------
- Accept the user's original business description.
- Provide the input to the prompt refinement workflow.
- Keep prompt refinement separate from specification persistence."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

class AIPromptRefinementRequestModel(BaseModel):
    """User-provided business description to refine before specification authoring."""

    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, max_length=20000)
