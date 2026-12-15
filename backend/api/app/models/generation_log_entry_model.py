"""generation_log_entry_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines a durable activity entry recorded during generation.

Responsibilities:
-----------------
- Record activity sequence, stage, status, and timestamp.
- Capture optional entity, field, and chunk context.
- Store execution metrics and internal error diagnostics."""

from pydantic import BaseModel, Field
from app.models.generation_log_stage_model import GenerationLogStage
from app.models.generation_log_status_model import GenerationLogStatus


class GenerationLogEntry(BaseModel):
    """
    One meaningful activity recorded during a generation job.
    """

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
    traceback: str | None = None
