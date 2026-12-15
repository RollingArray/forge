"""generation_quality_dimensions_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines measured quality dimensions for a generated dataset.

Responsibilities:
-----------------
- Represent population and distribution fidelity measurements.
- Represent relationship and identity-space utilization measurements.
- Expose statistical fidelity and performance measurements."""

from typing import Any
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationQualityDimensions(BaseModel):
    """Measured quality dimensions, excluding validation evidence."""

    population_fidelity: dict[str, Any] = Field(default_factory=dict)
    distribution_fidelity: dict[str, Any] = Field(default_factory=dict)
    relationship_fidelity: dict[str, Any] = Field(default_factory=dict)
    identity_space_utilization: dict[str, Any] = Field(default_factory=dict)
    statistical_fidelity: dict[str, Any] = Field(default_factory=dict)
    performance: dict[str, Any] = Field(default_factory=dict)
