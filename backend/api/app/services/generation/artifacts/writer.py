"""File: writer.py

Generation Artifact Writer

Author:
-------
Ranjoy Sen

Purpose:
--------
Publish generated entity chunks and manage artifact access.

Responsibilities:
-----------------
- Initialize generation artifact directories.
- Validate and serialize generated CSV chunks.
- Publish chunks and commit checkpoint evidence.
- Expose consolidated artifact paths.
"""


from __future__ import annotations

import hashlib
import csv
import io
from pathlib import Path
from typing import Any, Sequence

from .consolidation import GenerationArtifactConsolidationMixin
from app.core.data_paths import DATA_ROOT
from app.models.generation_persistence import (
    GenerationArtifactEvidence,
)
from app.services.generation.persistence.checkpoint_store import GenerationCheckpointStore
from app.repositories.file_persistence import (
    atomic_write_text,
    generation_file_lock,
)
from app.services.generation.persistence.errors import (
    ArtifactIntegrityError,
    CheckpointValidationError,
)

class GenerationArtifactWriter(GenerationArtifactConsolidationMixin):
    """Publish and commit generated entity chunks and consolidated outputs."""

    def __init__(
        self,
        checkpoint_store: GenerationCheckpointStore | None = None,
    ) -> None:
        self._data_directory = (
            DATA_ROOT
        )
        self._checkpoint_store = (
            checkpoint_store
            if checkpoint_store is not None
            else GenerationCheckpointStore()
        )

    def initialize_job(
        self,
        data_model_id: str,
        job_id: str,
    ) -> Path:
        """Create and return the generated-artifact directory for a job."""
        self._checkpoint_store._checkpoint_path(data_model_id, job_id)

        job_directory = self._job_directory(data_model_id, job_id)
        job_directory.mkdir(parents=True, exist_ok=True)
        return job_directory

    @staticmethod
    def _validate_component(value: str, label: str) -> None:
        GenerationCheckpointStore._validate_path_component(value, label)

    @staticmethod
    def _validate_fieldnames(fieldnames: Sequence[str]) -> list[str]:
        names = list(fieldnames)

        if (
            not names
            or any(
                not isinstance(name, str) or not name.strip()
                for name in names
            )
            or len(names) != len(set(names))
        ):
            raise ValueError("CSV field names must be non-empty and unique.")

        return names

    @classmethod
    def _serialize_chunk(
        cls,
        rows: Sequence[dict[str, Any]],
    ) -> tuple[str, list[str]]:
        if not rows:
            raise ValueError("A committed generation chunk cannot be empty.")

        if not all(isinstance(row, dict) for row in rows):
            raise ValueError("Every generation row must be a dictionary.")

        fieldnames = cls._validate_fieldnames(list(rows[0].keys()))

        for index, row in enumerate(rows):
            if list(row.keys()) != fieldnames:
                raise ValueError(
                    f"Generation row {index} has a different field schema."
                )

        buffer = io.StringIO(newline="")
        writer = csv.DictWriter(
            buffer,
            fieldnames=fieldnames,
            extrasaction="raise",
        )
        writer.writeheader()
        writer.writerows(rows)

        return buffer.getvalue(), fieldnames

    @staticmethod
    def _evidence(
        job_directory: Path,
        artifact_path: Path,
    ) -> GenerationArtifactEvidence:
        content_hash = hashlib.sha256()
        size_bytes = 0

        try:
            with artifact_path.open("rb") as handle:
                while block := handle.read(1024 * 1024):
                    size_bytes += len(block)
                    content_hash.update(block)
        except OSError as exc:
            raise ArtifactIntegrityError(
                f"Unable to calculate artifact evidence: {artifact_path}: {exc}"
            ) from exc

        relative_path = artifact_path.relative_to(
            job_directory
        ).as_posix()

        return GenerationArtifactEvidence(
            path=relative_path,
            size_bytes=size_bytes,
            sha256=content_hash.hexdigest(),
        )

    def write_chunk(
        self,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        chunk_number: int,
        rows: Sequence[dict[str, Any]],
        *,
        attempt_id: str,
        row_start: int,
    ) -> int:
        """
        Atomically publish one chunk and commit its evidence.

        row_start is the zero-based global row position of the first row.
        """
        self._validate_component(entity_name, "entity_name")

        if (
            not isinstance(chunk_number, int)
            or isinstance(chunk_number, bool)
            or chunk_number < 1
        ):
            raise ValueError("chunk_number must be a positive integer.")

        if (
            not isinstance(row_start, int)
            or isinstance(row_start, bool)
            or row_start < 0
        ):
            raise ValueError("row_start must be a non-negative integer.")

        if not isinstance(attempt_id, str) or not attempt_id:
            raise ValueError("attempt_id must be a non-empty string.")

        manifest = self._checkpoint_store.get(data_model_id, job_id)
        if manifest is None:
            raise CheckpointValidationError(
                f"Cannot publish a chunk without checkpoint for job {job_id}."
            )

        if manifest.attempt_id != attempt_id:
            raise CheckpointValidationError(
                "Generation attempt does not match the checkpoint."
            )

        entity = manifest.entities.get(entity_name)
        if entity is None:
            raise CheckpointValidationError(
                f"Unknown checkpoint entity '{entity_name}'."
            )

        expected_start = (chunk_number - 1) * manifest.chunk_size
        expected_count = min(
            manifest.chunk_size,
            entity.target_rows - expected_start,
        )

        if (
            row_start != expected_start
            or expected_count <= 0
            or len(rows) != expected_count
        ):
            raise CheckpointValidationError(
                f"Chunk {chunk_number} for {entity_name} must cover "
                f"row_start={expected_start} and row_count={expected_count}; "
                f"received row_start={row_start}, row_count={len(rows)}."
            )

        content, _ = self._serialize_chunk(rows)

        chunks_directory = (
            self._job_directory(data_model_id, job_id)
            / "generated"
            / entity_name
            / "chunks"
        )
        chunk_path = chunks_directory / f"chunk_{chunk_number:06d}.csv"
        job_directory = self._job_directory(data_model_id, job_id)

        relative_path = chunk_path.relative_to(job_directory).as_posix()
        content_bytes = content.encode("utf-8")

        expected_evidence = GenerationArtifactEvidence(
            path=relative_path,
            size_bytes=len(content_bytes),
            sha256=hashlib.sha256(content_bytes).hexdigest(),
        )

        existing = next(
            (
                chunk
                for chunk in entity.chunks
                if chunk.chunk_number == chunk_number
            ),
            None,
        )

        if existing is not None:
            if (
                existing.row_start != row_start
                or existing.row_count != len(rows)
                or existing.artifact != expected_evidence
            ):
                raise CheckpointValidationError(
                    f"Chunk {chunk_number} for {entity_name} is already "
                    "committed with different content or row positions."
                )

            self._checkpoint_store.verify_artifact(
                data_model_id=data_model_id,
                job_id=job_id,
                artifact=existing.artifact,
            )
            return len(rows)

        with generation_file_lock(chunk_path):
            # An uncommitted orphan may be safely replaced.
            # A committed chunk was rejected above and is never overwritten.
            atomic_write_text(chunk_path, content)

        self._checkpoint_store.commit_chunk(
            data_model_id=data_model_id,
            job_id=job_id,
            attempt_id=attempt_id,
            entity_name=entity_name,
            chunk_number=chunk_number,
            row_start=row_start,
            row_count=len(rows),
            artifact=expected_evidence,
        )

        return len(rows)


    def get_entity_csv_path(
        self,
        data_model_id: str,
        job_id: str,
        entity_name: str,
    ) -> Path:
        """Return the consolidated CSV path for one generated entity."""
        self._validate_component(data_model_id, "data_model_id")
        self._validate_component(job_id, "job_id")
        self._validate_component(entity_name, "entity_name")

        return (
            self._job_directory(data_model_id, job_id)
            / "generated"
            / f"{entity_name}.csv"
        )

    def _job_directory(
        self,
        data_model_id: str,
        job_id: str,
    ) -> Path:
        """Return the root artifact directory for a generation job."""
        self._validate_component(data_model_id, "data_model_id")
        self._validate_component(job_id, "job_id")

        return (
            self._data_directory
            / "data_model"
            / data_model_id
            / "generation"
            / job_id
        )
