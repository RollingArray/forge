"""Update Entity Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to update editable details and population of a FORGE entity.

Responsibilities:
-----------------
- Declare typed model fields: description, population, scaling.
- Implement model validation and behavior through: validate_population."""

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
