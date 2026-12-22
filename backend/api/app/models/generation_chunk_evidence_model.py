"""generation_chunk_evidence_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines durable evidence for a committed generation chunk.

Responsibilities:
-----------------
- Identify the committed chunk and its row range.
- Reference the published artifact evidence for the chunk.
- Record when the chunk was committed."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.models.generation_persistence_validation import _require_aware_datetime
from app.models.persistence_model import PersistenceModel
from app.models.generation_artifact_evidence_model import GenerationArtifactEvidence


class GenerationChunkEvidence(PersistenceModel):
    """Durable evidence for one committed entity chunk."""

    chunk_number: int = Field(strict=True, ge=1)
    row_start: int = Field(strict=True, ge=0)
    row_count: int = Field(strict=True, ge=1)
    artifact: GenerationArtifactEvidence
    committed_at: datetime

    @field_validator("committed_at")
    @classmethod
    def validate_committed_at(cls, value: datetime) -> datetime:
        return _require_aware_datetime(value)
