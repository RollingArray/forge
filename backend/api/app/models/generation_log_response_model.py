"""generation_log_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the public generation history response for one job.

Responsibilities:
-----------------
- Identify the data model and generation job.
- Return the public generation activity entries.
- Provide a stable response contract for generation history retrieval."""

from pydantic import BaseModel, Field
from app.models.generation_log_entry_response_model import GenerationLogEntryResponse


class GenerationLogResponse(BaseModel):
    """Public durable generation history for one job."""

    data_model_id: str
    job_id: str
    entries: list[GenerationLogEntryResponse] = Field(default_factory=list)
