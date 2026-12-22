"""generation_artifact_evidence_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines integrity evidence for an atomically published generation artifact.

Responsibilities:
-----------------
- Record the artifact's relative path and byte size.
- Store its SHA-256 checksum.
- Validate artifact evidence used by generation persistence."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.models.generation_persistence_validation import _SHA256_PATTERN, _validate_relative_artifact_path
from app.models.persistence_model import PersistenceModel


class GenerationArtifactEvidence(PersistenceModel):
    """Integrity evidence for one atomically published artifact."""

    path: str = Field(min_length=1)
    size_bytes: int = Field(strict=True, ge=1)
    sha256: str = Field(pattern=_SHA256_PATTERN)

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        return _validate_relative_artifact_path(value)

    @field_validator("sha256")
    @classmethod
    def normalize_sha256(cls, value: str) -> str:
        return value.lower()
