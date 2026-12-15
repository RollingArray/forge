"""generation_log_document_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the durable generation history document for one job.

Responsibilities:
-----------------
- Identify the data model and generation job.
- Associate an optional user identifier with the history.
- Store the ordered generation activity entries and schema version."""

from pydantic import BaseModel, Field
from app.models.generation_log_entry_model import GenerationLogEntry


class GenerationLogDocument(BaseModel):
    """
    Durable generation history for one generation job.
    """

    schema_version: int = 1
    data_model_id: str
    job_id: str
    user_id: str | None = None
    entries: list[GenerationLogEntry] = Field(default_factory=list)
