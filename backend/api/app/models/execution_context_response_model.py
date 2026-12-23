"""
File: execution_context_response_model.py
Title: Execution Context Response Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the response containing data models available to execution navigation.

Responsibilities:
-----------------
- Return the data models visible to the current user.
- Use the execution context data model for each entry.
- Default the collection to an empty list.
"""

from pydantic import BaseModel, Field

from app.models.execution_context_data_model_model import ExecutionContextDataModel

class ExecutionContextResponse(BaseModel):
    """All data models available to the execution navigation selector."""

    data_models: list[ExecutionContextDataModel] = Field(default_factory=list)
