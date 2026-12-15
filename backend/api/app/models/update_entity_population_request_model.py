"""Update Entity Population Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to update a FORGE entity population.

Responsibilities:
-----------------
- Declare typed model fields: count.
- Implement model validation and behavior through: validate_count."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

class UpdateEntityPopulationRequest(BaseModel):
    """Request to update a FORGE entity population."""

    model_config = ConfigDict(extra="forbid")

    count: int = Field(
        ge=0,
    )

    @field_validator("count", mode="before")
    @classmethod
    def validate_count(cls, value: object) -> object:
        """Reject booleans even though bool is an int subclass in Python."""

        if isinstance(value, bool):
            raise ValueError("count must be an integer.")

        return value
