"""
File: execution_context_job_model_model.py
Title: Execution Context Job Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent the generation job information needed by execution navigation.

Responsibilities:
-----------------
- Identify the generation job and its current status.
- Expose job progress as a value between zero and one.
- Report target and generated row counts.
- Include the job creation timestamp.
"""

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
