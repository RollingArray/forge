"""ai_entity_proposal_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the input contract for AI-assisted entity authoring.

Responsibilities:
-----------------
- Identify the data model being modified.
- Accept the authoring prompt and regeneration flag.
- Support proposing an entity without persisting it directly."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

class AIEntityProposalRequestModel(BaseModel):
    """Request an entity proposal without persisting it."""

    model_config = ConfigDict(extra="forbid")

    data_model_id: str = Field(min_length=1)
    regenerate: bool = False
    prompt: str = Field(min_length=1, max_length=2000)

    @field_validator("prompt", mode="before")
    @classmethod
    def validate_prompt(cls, value: object) -> object:
        if not isinstance(value, str):
            raise ValueError("prompt must be a string.")
        value = value.strip()
        if not value:
            raise ValueError("prompt must not be empty.")
        return value
