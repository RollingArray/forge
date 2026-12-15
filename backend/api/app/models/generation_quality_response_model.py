"""generation_quality_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the quality measurements response for a generation job.

Responsibilities:
-----------------
- Identify the data model and generation job.
- Return the quality dimensions when available.
- Provide a typed API contract for quality retrieval."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.models.generation_quality_dimensions_model import GenerationQualityDimensions


class GenerationQualityResponse(BaseModel):
    """Quality measurements for a generation job."""

    data_model_id: str
    job_id: str
    quality: GenerationQualityDimensions | None = None
