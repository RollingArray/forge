"""Update Entity Population Scaling Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to update the population scaling behavior of an entity.

Responsibilities:
-----------------
- Declare typed model fields: scaling.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.population_scaling_model import PopulationScaling

class UpdateEntityPopulationScalingRequest(BaseModel):
    """Request to update the population scaling behavior of an entity."""

    model_config = ConfigDict(extra="forbid")

    scaling: PopulationScaling
