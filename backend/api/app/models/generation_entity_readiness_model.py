"""generation_entity_readiness_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines generation readiness information for one entity.

Responsibilities:
-----------------
- Identify the entity and its target row count.
- Expose its position in the generation order.
- List entity dependencies required for generation."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationEntityReadiness(BaseModel):
    """Readiness information for one entity."""

    entity_name: str
    target_rows: int = Field(ge=0)
    generation_order: int = Field(ge=0)
    dependencies: list[str] = Field(default_factory=list)
