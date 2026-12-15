"""generation_result_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the aggregate result of a generation job.

Responsibilities:
-----------------
- Identify the data model, job, and final job status.
- Record seed, scenario, and requested and generated row counts.
- Include elapsed time and per-entity results."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.models.generation_job_status_model import GenerationJobStatus
from app.models.generation_entity_result_model import GenerationEntityResult


class GenerationResult(BaseModel):
    data_model_id: str
    job_id: str
    status: GenerationJobStatus
    seed: int
    scenario: str
    requested_rows: int = Field(ge=0)
    generated_rows: int = Field(ge=0)
    elapsed_seconds: float = Field(ge=0)
    entities: list[GenerationEntityResult] = Field(default_factory=list)
