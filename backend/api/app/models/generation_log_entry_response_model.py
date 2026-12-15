"""generation_log_entry_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the public representation of a generation activity entry.

Responsibilities:
-----------------
- Expose activity sequence, stage, status, and timestamp.
- Return optional entity, field, chunk, and execution metrics.
- Provide error summaries without exposing internal traceback details."""

from pydantic import BaseModel, Field
from app.models.generation_log_stage_model import GenerationLogStage
from app.models.generation_log_status_model import GenerationLogStatus


class GenerationLogEntryResponse(BaseModel):
    """Public generation activity entry without internal traceback details."""

    sequence: int
    timestamp: str | None = None
    entity_name: str | None = None
    stage: GenerationLogStage
    status: GenerationLogStatus
    field_name: str | None = None
    chunk_number: int | None = None
    call_number: int | None = None
    requested_count: int | None = None
    generated_rows: int | None = None
    elapsed_seconds: float | None = None
    throughput_rows_per_second: float | None = None
    peak_memory_mb: float | None = None
    error_type: str | None = None
    error_message: str | None = None
