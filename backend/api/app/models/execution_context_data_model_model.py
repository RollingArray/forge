"""
File: execution_context_data_model_model.py
Title: Execution Context Data Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent a visible data model and its associated generation jobs.

Responsibilities:
-----------------
- Identify the data model and expose its display name.
- Include the generation jobs associated with the data model.
- Default the job collection to an empty list.
"""

from pydantic import BaseModel, Field

from app.models.execution_context_job_model_model import ExecutionContextJobModel

class ExecutionContextDataModel(BaseModel):
    """A visible data model and its generation jobs."""

    data_model_id: str
    name: str
    jobs: list[ExecutionContextJobModel] = Field(default_factory=list)
