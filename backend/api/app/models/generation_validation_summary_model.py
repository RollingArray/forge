"""generation_validation_summary_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the detailed validation summary for generated data.

Responsibilities:
-----------------
- Report validation outcome and entity count.
- Compare expected and generated row counts.
- Expose validation errors, warnings, and supporting evidence."""

from typing import Any
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationValidationSummary(BaseModel):
    valid: bool
    entity_count: int = Field(ge=0)
    expected_rows: int = Field(ge=0)
    generated_rows: int = Field(ge=0)
    error_count: int = Field(ge=0)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    evidence: dict[str, Any] = Field(default_factory=dict)
