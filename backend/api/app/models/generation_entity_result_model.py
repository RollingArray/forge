"""generation_entity_result_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the execution result and metrics for one generated entity.

Responsibilities:
-----------------
- Report target and generated row counts.
- Expose elapsed time, memory, and throughput measurements.
- Include semantic call and chunk execution details."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.models.generation_semantic_call_progress_model import GenerationSemanticCallProgress
from app.models.generation_chunk_progress_model import GenerationChunkProgress


class GenerationEntityResult(BaseModel):
    entity_name: str
    target_rows: int = Field(ge=0)
    generated_rows: int = Field(ge=0)
    elapsed_seconds: float | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)
    throughput_rows_per_second: float | None = Field(default=None, ge=0)
    vocabulary_semantic_calls: list[GenerationSemanticCallProgress] = Field(
        default_factory=list,
    )
    chunks: list[GenerationChunkProgress] = Field(default_factory=list)
