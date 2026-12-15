"""generation_chunk_progress_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines execution telemetry for one generation chunk.

Responsibilities:
-----------------
- Report target and generated row counts and chunk status.
- Expose elapsed time, memory, and throughput measurements.
- Include semantic call progress associated with the chunk."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.models.generation_entity_status_model import GenerationEntityStatus
from app.models.generation_semantic_call_progress_model import GenerationSemanticCallProgress


class GenerationChunkProgress(BaseModel):
    """Execution telemetry for one generation chunk."""

    chunk_number: int = Field(ge=1)
    target_rows: int = Field(ge=0)
    generated_rows: int = Field(default=0, ge=0)
    status: GenerationEntityStatus = GenerationEntityStatus.NOT_STARTED
    elapsed_seconds: float | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)
    throughput_rows_per_second: float | None = Field(default=None, ge=0)
    unique_semantic_calls: list[GenerationSemanticCallProgress] = Field(
        default_factory=list,
    )
