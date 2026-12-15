"""ai_data_model_suggestion_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the input contract for AI-generated Data Model suggestions.

Responsibilities:
-----------------
- Accept the user's natural-language prompt.
- Indicate whether the suggestion should be regenerated.
- Provide a validated request payload for model suggestion workflows."""

from __future__ import annotations

from pydantic import BaseModel, Field

class AIDataModelSuggestionRequestModel(BaseModel):
    """Request for an AI-generated Data Model proposal."""

    prompt: str = Field(
        min_length=1,
        max_length=4000,
    )
    regenerate: bool = False
