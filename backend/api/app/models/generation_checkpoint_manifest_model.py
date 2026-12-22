"""generation_checkpoint_manifest_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the authoritative versioned checkpoint manifest for a generation job.

Responsibilities:
-----------------
- Identify the generation job and its specification fingerprint.
- Record deterministic generation parameters and attempt identity.
- Store per-entity checkpoint state and manifest timestamps."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.models.generation_persistence_validation import _SHA256_PATTERN, _artifact_path_collision_key, _require_aware_datetime
from app.models.persistence_model import PersistenceModel
from app.models.generation_entity_checkpoint_model import GenerationEntityCheckpoint


class GenerationCheckpointManifest(PersistenceModel):
    """Authoritative v2 checkpoint manifest for one generation job."""

    schema_version: Literal[2] = 2
    data_model_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    specification_hash: str = Field(pattern=_SHA256_PATTERN)
    seed: int = Field(strict=True)
    chunk_size: int = Field(strict=True, ge=1)
    algorithm_version: str = Field(min_length=1)
    attempt_id: str = Field(min_length=1)
    entities: dict[str, GenerationEntityCheckpoint] = Field(min_length=1)
    created_at: datetime
    updated_at: datetime

    @field_validator("specification_hash")
    @classmethod
    def normalize_specification_hash(cls, value: str) -> str:
        return value.lower()

    @field_validator("created_at", "updated_at")
    @classmethod
    def validate_timestamps(cls, value: datetime) -> datetime:
        return _require_aware_datetime(value)

    @model_validator(mode="after")
    def validate_manifest(self) -> GenerationCheckpointManifest:
        if self.updated_at < self.created_at:
            raise ValueError("updated_at cannot be earlier than created_at.")

        artifact_paths: set[str] = set()

        for entity_name, entity in self.entities.items():
            if not entity_name.strip():
                raise ValueError("Entity names must be non-empty.")

            for chunk in entity.chunks:
                expected_row_start = (chunk.chunk_number - 1) * self.chunk_size

                if chunk.row_start != expected_row_start:
                    raise ValueError(
                        f"Entity '{entity_name}' chunk {chunk.chunk_number} "
                        f"must start at row {expected_row_start}."
                    )

                expected_row_count = min(
                    self.chunk_size,
                    entity.target_rows - expected_row_start,
                )

                if expected_row_count <= 0:
                    raise ValueError(
                        f"Entity '{entity_name}' chunk {chunk.chunk_number} "
                        "starts beyond the entity target."
                    )

                if chunk.row_count != expected_row_count:
                    raise ValueError(
                        f"Entity '{entity_name}' chunk {chunk.chunk_number} "
                        f"must contain exactly {expected_row_count} rows."
                    )

                artifact_key = _artifact_path_collision_key(
                    chunk.artifact.path
                )
                if artifact_key in artifact_paths:
                    raise ValueError(
                        f"Artifact path '{chunk.artifact.path}' collides with "
                        "another artifact path in the manifest."
                    )

                artifact_paths.add(artifact_key)

            output = entity.finalization.output
            if output is not None:
                output_key = _artifact_path_collision_key(output.path)
                if output_key in artifact_paths:
                    raise ValueError(
                        f"Artifact path '{output.path}' collides with "
                        "another artifact path in the manifest."
                    )

                artifact_paths.add(output_key)

        return self
