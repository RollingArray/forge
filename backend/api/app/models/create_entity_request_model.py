"""Create Entity Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to create a FORGE specification entity.

Responsibilities:
-----------------
- Declare typed model fields: name, description, population.
- Implement model validation and behavior through: validate_name."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.entity_population_model_model import EntityPopulationModel

class CreateEntityRequest(BaseModel):
    """Request to create a FORGE specification entity."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=1,
    )

    description: str = Field(default="", max_length=500)

    population: EntityPopulationModel | None = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: object) -> object:
        """Require a non-empty entity name after trimming whitespace."""

        if not isinstance(value, str):
            raise ValueError("name must be a string.")

        value = value.strip()

        if not value:
            raise ValueError("name must not be empty.")

        return value
