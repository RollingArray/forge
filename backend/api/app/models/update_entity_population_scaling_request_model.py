"""
File: update_entity_population_scaling_request_model.py
Title: Update Entity Population Scaling Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a request to update the population scaling mode of an entity.

Responsibilities:
-----------------
- Carry the replacement population scaling mode.
- Use the shared PopulationScaling enumeration.
- Reject unexpected request properties.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.population_scaling_model import PopulationScaling

class UpdateEntityPopulationScalingRequest(BaseModel):
    """Request to update the population scaling behavior of an entity."""

    model_config = ConfigDict(extra="forbid")

    scaling: PopulationScaling
