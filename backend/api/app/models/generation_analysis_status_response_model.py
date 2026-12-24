"""generation_analysis_status_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the API response for an independent generation analysis.

Responsibilities:
-----------------
- Expose analysis identity and lifecycle status.
- Return execution attempt and lifecycle timestamps.
- Include the latest analysis progress and any error information."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.models.generation_analysis_model import GenerationAnalysisProgress
from app.models.generation_analysis_status_record_model import GenerationAnalysisStatus
from datetime import datetime


class GenerationAnalysisStatusResponse(BaseModel):
    """Lifecycle state of an independently executed analysis."""

    data_model_id: str
    job_id: str
    analysis_type: str
    status: GenerationAnalysisStatus | Literal["NOT_RUN"]
    run_id: str | None = None
    attempt_count: int = Field(default=0, ge=0)
    queued_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None
    progress: GenerationAnalysisProgress | None = None
