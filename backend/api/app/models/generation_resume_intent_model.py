"""generation_resume_intent_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the durable intent to supersede a generation attempt.

Responsibilities:
-----------------
- Identify the previous generation attempt.
- Identify the new generation attempt.
- Preserve resume intent for generation lifecycle recovery."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationResumeIntent(BaseModel):
    """Durable intent to supersede a generation execution attempt."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        strict=True,
    )

    previous_attempt_id: str = Field(min_length=1, max_length=128)
    new_attempt_id: str = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def validate_attempt_transition(self) -> "GenerationResumeIntent":
        if not self.previous_attempt_id.strip():
            raise ValueError("previous_attempt_id must not be blank.")

        if not self.new_attempt_id.strip():
            raise ValueError("new_attempt_id must not be blank.")

        if self.previous_attempt_id == self.new_attempt_id:
            raise ValueError(
                "A resume intent must use a different new attempt ID."
            )

        return self
