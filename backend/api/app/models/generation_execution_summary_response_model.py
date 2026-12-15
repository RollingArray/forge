"""generation_execution_summary_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines compact execution metrics for the generation Results summary.

Responsibilities:
-----------------
- Identify the data model and generation job.
- Report job status and aggregate row counts.
- Expose execution time, memory, and entity completion metrics."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.models.generation_job_status_model import GenerationJobStatus


class GenerationExecutionSummaryResponse(BaseModel):
    """Compact execution metrics for the Results summary screen."""

    data_model_id: str
    job_id: str
    status: GenerationJobStatus
    total_target_rows: int = Field(ge=0)
    total_generated_rows: int = Field(default=0, ge=0)
    elapsed_seconds: float | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)
    entity_count: int = Field(default=0, ge=0)
    completed_entity_count: int = Field(default=0, ge=0)
    failed_entity_count: int = Field(default=0, ge=0)

    @computed_field
    @property
    def throughput_rows_per_second(self) -> float | None:
        if (
            self.total_generated_rows <= 0
            or self.elapsed_seconds is None
            or self.elapsed_seconds <= 0
        ):
            return None

        return self.total_generated_rows / self.elapsed_seconds
