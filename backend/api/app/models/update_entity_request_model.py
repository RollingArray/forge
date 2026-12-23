"""
File: update_entity_request_model.py
Title: Update Entity Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a request to update the editable properties of a FORGE entity.

Responsibilities:
-----------------
- Carry the optional entity description.
- Represent an optional non-negative population count.
- Allow an optional population scaling mode.
- Reject boolean values supplied as population counts.
- Reject unexpected request properties.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.population_scaling_model import PopulationScaling

class UpdateEntityRequest(BaseModel):
    """Request to update editable details and population of a FORGE entity."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(default="", max_length=500)

    population: int | None = Field(
        default=None,
        ge=0,
    )

    scaling: PopulationScaling | None = None

    @field_validator("population", mode="before")
    @classmethod
    def validate_population(cls, value: object) -> object:
        """Reject booleans as population counts."""
        if isinstance(value, bool):
            raise ValueError("population must be an integer.")
        return value
