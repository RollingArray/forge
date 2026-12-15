"""generation_quality_profile_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the measured quality profile for a completed generation.

Responsibilities:
-----------------
- Expose population and distribution fidelity measurements.
- Include relationship, identity, and statistical quality dimensions.
- Include performance and validation information."""

from typing import Any
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationQualityProfile(BaseModel):
    """Measured quality profile for a completed generation."""

    population_fidelity: dict[str, Any] = Field(default_factory=dict)
    distribution_fidelity: dict[str, Any] = Field(default_factory=dict)
    relationship_fidelity: dict[str, Any] = Field(default_factory=dict)
    identity_space_utilization: dict[str, Any] = Field(default_factory=dict)
    statistical_fidelity: dict[str, Any] = Field(default_factory=dict)
    performance: dict[str, Any] = Field(default_factory=dict)
    validation: dict[str, Any] = Field(default_factory=dict)
