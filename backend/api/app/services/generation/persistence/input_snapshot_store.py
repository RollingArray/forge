"""
File: generation_input_snapshot_store.py
Generation Input Snapshot Store

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides create-only persistence for immutable generation input snapshots.

Responsibilities:
-----------------
- Initialize and retrieve snapshots for generation jobs.
- Validate snapshot identity and specification content hashes.
- Reject overwrites, corrupt records, and invalid snapshot data.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import ValidationError

from app.models.generation_persistence import GenerationJobInputSnapshot
from app.services.generation.persistence.checkpoint_store import (
    GenerationCheckpointStore,
    compute_specification_hash,
)
from app.repositories.file_persistence import (
    atomic_write_text,
    generation_file_lock,
)
from app.services.generation.persistence.errors import (
    InputSnapshotAlreadyExistsError,
    InputSnapshotCorruptError,
    InputSnapshotIdentityMismatchError,
    InputSnapshotValidationError,
    PersistenceOperationError,
)


class GenerationInputSnapshotStore:
    """Persist and verify the immutable inputs associated with a generation job."""

    def __init__(self) -> None:
        self._root = (
            Path(__file__).resolve().parents[2]
            / "data"
            / "data_model"
        )

    def _snapshot_path(self, data_model_id: str, job_id: str) -> Path:
        GenerationCheckpointStore._validate_path_component(
            data_model_id,
            "data_model_id",
        )
        GenerationCheckpointStore._validate_path_component(
            job_id,
            "job_id",
        )

        return (
            self._root
            / data_model_id
            / "generation"
            / job_id
            / "input.json"
        )

    def initialize(self, snapshot: GenerationJobInputSnapshot) -> None:
        """Persist a snapshot exactly once. Existing snapshots are never replaced."""

        if not isinstance(snapshot, GenerationJobInputSnapshot):
            raise TypeError(
                "GenerationInputSnapshotStore.initialize requires "
                "GenerationJobInputSnapshot."
            )

        expected_hash = compute_specification_hash(snapshot.specification)
        if expected_hash != snapshot.specification_hash:
            raise InputSnapshotValidationError(
                "Input snapshot specification hash does not match its content."
            )

        path = self._snapshot_path(
            snapshot.data_model_id,
            snapshot.job_id,
        )

        try:
            with generation_file_lock(path):
                if path.exists():
                    raise InputSnapshotAlreadyExistsError(
                        f"Input snapshot already exists for job '{snapshot.job_id}'."
                    )

                atomic_write_text(
                    path,
                    snapshot.model_dump_json(indent=2),
                )
        except InputSnapshotAlreadyExistsError:
            raise
        except OSError as exc:
            raise PersistenceOperationError(
                f"Unable to persist input snapshot for job "
                f"'{snapshot.job_id}': {exc}"
            ) from exc

    def get(
        self,
        data_model_id: str,
        job_id: str,
    ) -> GenerationJobInputSnapshot | None:
        """Load and verify a snapshot. Return None only when it is missing."""

        path = self._snapshot_path(data_model_id, job_id)

        try:
            with generation_file_lock(path):
                snapshot = self._read_locked(path)
        except (InputSnapshotCorruptError, InputSnapshotValidationError):
            raise
        except OSError as exc:
            raise PersistenceOperationError(
                f"Unable to read input snapshot for job '{job_id}': {exc}"
            ) from exc

        if snapshot is None:
            return None

        if (
            snapshot.data_model_id != data_model_id
            or snapshot.job_id != job_id
        ):
            raise InputSnapshotIdentityMismatchError(
                "Input snapshot identity does not match its requested location."
            )

        actual_hash = compute_specification_hash(snapshot.specification)
        if actual_hash != snapshot.specification_hash:
            raise InputSnapshotCorruptError(
                f"Input snapshot specification hash mismatch for job '{job_id}'."
            )

        return snapshot

    @staticmethod
    def _read_locked(path: Path) -> GenerationJobInputSnapshot | None:
        try:
            content = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        except UnicodeDecodeError as exc:
            raise InputSnapshotCorruptError(
                f"Input snapshot contains invalid UTF-8: '{path}'."
            ) from exc
        except OSError as exc:
            raise PersistenceOperationError(
                f"Unable to read input snapshot '{path}': {exc}"
            ) from exc

        try:
            payload = json.loads(content)
        except json.JSONDecodeError as exc:
            raise InputSnapshotCorruptError(
                f"Input snapshot contains invalid JSON: '{path}'."
            ) from exc

        if not isinstance(payload, dict):
            raise InputSnapshotCorruptError(
                f"Input snapshot root must be a JSON object: '{path}'."
            )

        try:
            return GenerationJobInputSnapshot.model_validate(payload)
        except ValidationError as exc:
            raise InputSnapshotValidationError(
                f"Input snapshot violates its persistence schema: "
                f"'{path}': {exc}"
            ) from exc
