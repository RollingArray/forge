"""Execution Context Data Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
A visible data model and its generation jobs.

Responsibilities:
-----------------
- Declare typed model fields: data_model_id, name, jobs.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from pydantic import BaseModel, Field

from app.models.execution_context_job_model_model import ExecutionContextJobModel

class ExecutionContextDataModel(BaseModel):
    """A visible data model and its generation jobs."""

    data_model_id: str
    name: str
    jobs: list[ExecutionContextJobModel] = Field(default_factory=list)
