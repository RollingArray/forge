"""generation_validation_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the validation report response for a generation job.

Responsibilities:
-----------------
- Identify the data model and generation job.
- Return the validation summary when available.
- Provide a typed API contract for validation retrieval."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.models.generation_validation_summary_model import GenerationValidationSummary


class GenerationValidationResponse(BaseModel):
    """Validation report for a generation job."""

    data_model_id: str
    job_id: str
    validation: GenerationValidationSummary | None = None
