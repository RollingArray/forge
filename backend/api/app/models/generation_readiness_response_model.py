"""generation_readiness_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines structured readiness information for data generation.

Responsibilities:
-----------------
- Report whether the data model is ready for generation.
- Expose entity counts, target rows, and generation order.
- Return entity readiness details, warnings, errors, and generation settings."""

from typing import Any
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.models.generation_entity_readiness_model import GenerationEntityReadiness


class GenerationReadinessResponse(BaseModel):
    """Structured readiness information for data generation."""

    data_model_id: str
    ready: bool
    entity_count: int = Field(ge=0)
    total_target_rows: int = Field(ge=0)
    generation_order: list[str] = Field(default_factory=list)
    entities: list[GenerationEntityReadiness] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    generation: dict[str, Any] = Field(default_factory=dict)
