"""generation_validation_summary_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines compact validation metrics for the Results summary screen.

Responsibilities:
-----------------
- Identify the data model and generation job.
- Report validation outcome and row counts.
- Summarize checked entities, relationships, constraints, errors, and warnings."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationValidationSummaryResponse(BaseModel):
    """Compact validation metrics for the Results summary screen."""

    data_model_id: str
    job_id: str
    valid: bool | None = None
    rows_validated: int = Field(default=0, ge=0)
    expected_rows: int = Field(default=0, ge=0)
    entities_checked: int = Field(default=0, ge=0)
    relationships_checked: int = Field(default=0, ge=0)
    constraints_checked: int = Field(default=0, ge=0)
    error_count: int = Field(default=0, ge=0)
    warning_count: int = Field(default=0, ge=0)
