"""generation_job_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the public API representation of a generation job.

Responsibilities:
-----------------
- Expose job identity, status, and lifecycle timestamps.
- Report aggregate progress and per-entity execution details.
- Include validation, quality, performance, and error information."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from datetime import datetime
from app.models.generation_job_status_model import GenerationJobStatus
from app.models.generation_entity_progress_model import GenerationEntityProgress
from app.models.generation_validation_summary_model import GenerationValidationSummary
from app.models.generation_quality_profile_model import GenerationQualityProfile


class GenerationJobResponse(BaseModel):
    """Production API representation of a generation job."""

    data_model_id: str
    job_id: str
    status: GenerationJobStatus

    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None

    total_target_rows: int = Field(ge=0)
    total_generated_rows: int = Field(default=0, ge=0)
    progress: float = Field(default=0.0, ge=0.0, le=1.0)
    elapsed_seconds: float | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)

    entities: list[GenerationEntityProgress] = Field(
        default_factory=list,
    )
    validation: GenerationValidationSummary | None = None
    quality: GenerationQualityProfile | None = None

    error: str | None = None

    @computed_field
    @property
    def throughput_rows_per_second(self) -> float | None:
        if (
            self.started_at is None
            or self.completed_at is None
            or self.total_generated_rows <= 0
        ):
            return None

        if self.elapsed_seconds is None or self.elapsed_seconds <= 0:
            return None

        return self.total_generated_rows / self.elapsed_seconds
