"""generation_entity_progress_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines execution progress for one generated entity.

Responsibilities:
-----------------
- Report target rows, generated rows, and chunk completion.
- Expose entity status and execution performance measurements.
- Include semantic call telemetry and individual chunk progress."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.constants.generation import DEFAULT_GENERATION_CHUNK_SIZE
from app.models.generation_entity_status_model import GenerationEntityStatus
from app.models.generation_semantic_call_progress_model import GenerationSemanticCallProgress
from app.models.generation_chunk_progress_model import GenerationChunkProgress


class GenerationEntityProgress(BaseModel):
    """Execution progress for one entity."""

    entity_name: str
    target_rows: int = Field(ge=0)
    generated_rows: int = Field(default=0, ge=0)
    chunk_size: int = Field(default=DEFAULT_GENERATION_CHUNK_SIZE, ge=1)
    completed_chunks: int = Field(default=0, ge=0)
    total_chunks: int = Field(default=0, ge=0)
    status: GenerationEntityStatus = GenerationEntityStatus.NOT_STARTED
    elapsed_seconds: float | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)
    throughput_rows_per_second: float | None = Field(default=None, ge=0)
    vocabulary_semantic_calls: list[GenerationSemanticCallProgress] = Field(
        default_factory=list,
    )
    chunks: list[GenerationChunkProgress] = Field(
        default_factory=list,
    )
