"""generation_job_input_snapshot_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the immutable, versioned input specification for a generation job.

Responsibilities:
-----------------
- Identify the data model and generation job.
- Persist the specification and its content hash.
- Record the snapshot schema version and creation timestamp."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.models.generation_persistence_validation import _SHA256_PATTERN, _require_aware_datetime
from app.models.persistence_model import PersistenceModel


class GenerationJobInputSnapshot(PersistenceModel):
    """Immutable, versioned input specification for one generation job."""

    schema_version: Literal[1] = 1
    data_model_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    specification: dict[str, Any]
    specification_hash: str = Field(pattern=_SHA256_PATTERN)
    created_at: datetime

    @field_validator("specification_hash")
    @classmethod
    def normalize_specification_hash(cls, value: str) -> str:
        return value.lower()

    @field_validator("created_at")
    @classmethod
    def validate_created_at(cls, value: datetime) -> datetime:
        return _require_aware_datetime(value)
