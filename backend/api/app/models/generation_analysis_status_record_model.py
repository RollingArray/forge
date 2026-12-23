"""generation_analysis_status_record_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the durable status record for an independent generation analysis.

Responsibilities:
-----------------
- Identify the data model, job, and analysis type.
- Track queue, execution, completion, and failure state.
- Persist attempt metadata, timestamps, errors, and progress."""

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import Field

from app.models.generation_analysis_progress_model import GenerationAnalysisProgress
from app.models.persistence_model import PersistenceModel


class GenerationAnalysisStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class GenerationAnalysisStatusRecord(PersistenceModel):
    schema_version: Literal[1] = 1
    data_model_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    analysis_type: Literal["validation", "quality"]
    status: GenerationAnalysisStatus
    run_id: str = Field(min_length=1)
    attempt_count: int = Field(ge=1)
    created_at: datetime
    queued_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    updated_at: datetime
    error: str | None = None
    progress: GenerationAnalysisProgress | None = None
