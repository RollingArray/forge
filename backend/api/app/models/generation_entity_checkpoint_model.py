"""generation_entity_checkpoint_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines authoritative checkpoint state for one generated entity.

Responsibilities:
-----------------
- Record the entity's target row count.
- Store durable evidence for committed chunks.
- Track the entity's output finalization state."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.models.persistence_model import PersistenceModel
from app.models.generation_chunk_evidence_model import GenerationChunkEvidence
from app.models.generation_finalization_status_model import GenerationFinalizationStatus
from app.models.generation_finalization_model import GenerationFinalization


class GenerationEntityCheckpoint(PersistenceModel):
    """Authoritative checkpoint state for one generated entity."""

    target_rows: int = Field(strict=True, ge=0)
    chunks: list[GenerationChunkEvidence] = Field(default_factory=list)
    finalization: GenerationFinalization = Field(
        default_factory=GenerationFinalization
    )

    @model_validator(mode="after")
    def validate_chunks(self) -> GenerationEntityCheckpoint:
        chunk_numbers = [chunk.chunk_number for chunk in self.chunks]

        if len(chunk_numbers) != len(set(chunk_numbers)):
            raise ValueError("Chunk numbers must be unique.")

        if chunk_numbers != sorted(chunk_numbers):
            raise ValueError("Chunks must be ordered by ascending chunk number.")

        previous_end = 0
        for chunk in self.chunks:
            if chunk.row_start < previous_end:
                raise ValueError("Committed chunk row ranges cannot overlap.")

            chunk_end = chunk.row_start + chunk.row_count
            if chunk_end > self.target_rows:
                raise ValueError("Committed chunk rows exceed the entity target.")

            previous_end = chunk_end

        if (
            self.finalization.status == GenerationFinalizationStatus.COMMITTED
            and sum(chunk.row_count for chunk in self.chunks) != self.target_rows
        ):
            raise ValueError(
                "Entity finalization requires all target rows to be committed."
            )

        return self

    @property
    def committed_rows(self) -> int:
        """Derive committed rows exclusively from committed chunk evidence."""

        return sum(chunk.row_count for chunk in self.chunks)
