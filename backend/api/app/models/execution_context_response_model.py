"""Execution Context Response Model

Author:
-------
Ranjoy Sen

Purpose:
--------
All data models available to the execution navigation selector.

Responsibilities:
-----------------
- Declare typed model fields: data_models.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from pydantic import BaseModel, Field

from app.models.execution_context_data_model_model import ExecutionContextDataModel

class ExecutionContextResponse(BaseModel):
    """All data models available to the execution navigation selector."""

    data_models: list[ExecutionContextDataModel] = Field(default_factory=list)
