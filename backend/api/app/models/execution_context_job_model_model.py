"""Execution Context Job Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Minimal generation job information for navigation.

Responsibilities:
-----------------
- Declare typed model fields: job_id, status, progress, total_target_rows, total_generated_rows, created_at.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.generation_model import GenerationJobStatus

class ExecutionContextJobModel(BaseModel):
    """Minimal generation job information for navigation."""

    job_id: str
    status: GenerationJobStatus
    progress: float = Field(ge=0.0, le=1.0)
    total_target_rows: int = Field(ge=0)
    total_generated_rows: int = Field(ge=0)
    created_at: datetime
