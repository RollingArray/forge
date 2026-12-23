"""
File: entity_population_model_model.py
Title: Entity Population Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent the population configuration associated with a FORGE entity.

Responsibilities:
-----------------
- Carry an optional non-negative population count.
- Represent whether the entity population is fixed or scalable.
- Reject boolean values where an integer population count is expected.
- Reject unexpected configuration properties.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.population_scaling_model import PopulationScaling

class EntityPopulationModel(BaseModel):
    """Population configuration for a FORGE entity."""

    model_config = ConfigDict(extra="forbid")

    count: int | None = Field(
        default=None,
        ge=0,
    )

    scaling: PopulationScaling = Field(
        default=PopulationScaling.SCALABLE,
    )

    @field_validator("count", mode="before")
    @classmethod
    def validate_count(cls, value: object) -> object:
        """Reject booleans even though bool is an int subclass in Python."""

        if isinstance(value, bool):
            raise ValueError("population.count must be an integer.")

        return value
