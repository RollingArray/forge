"""File: checkpoint_attempts.py

Checkpoint Attempts

Author:
-------
Ranjoy Sen

Purpose:
--------
Generation attempt supersession and identity validation.

Responsibilities:
-----------------
- Supersede generation attempts atomically.
- Preserve committed chunk and finalization evidence.
- Validate immutable generation identity components.
"""
from __future__ import annotations

from ._checkpoint_support import *


class CheckpointAttemptMixin:


    def supersede_attempt(
        self,
        *,
        data_model_id: str,
        job_id: str,
        expected_attempt_id: str,
        new_attempt_id: str,
    ) -> GenerationCheckpointManifest:
        """Atomically move a checkpoint to a new execution attempt.

        The caller must hold the job's OS-managed execution lease.
        Committed chunk and finalization evidence remain immutable.
        Only an IN_PROGRESS finalization is reset to PENDING.
        """

        if (
            not isinstance(expected_attempt_id, str)
            or not expected_attempt_id.strip()
        ):
            raise ValueError("expected_attempt_id must be a non-empty string.")

        if (
            not isinstance(new_attempt_id, str)
            or not new_attempt_id.strip()
        ):
            raise ValueError("new_attempt_id must be a non-empty string.")

        if new_attempt_id == expected_attempt_id:
            raise CheckpointValidationError(
                "A superseding attempt must have a different attempt ID."
            )

        path = self._checkpoint_path(data_model_id, job_id)

        with generation_file_lock(path):
            manifest = self._read_locked(path)

            if manifest is None:
                raise CheckpointValidationError(
                    f"Checkpoint does not exist for job '{job_id}'."
                )

            if (
                manifest.data_model_id != data_model_id
                or manifest.job_id != job_id
                or manifest.attempt_id != expected_attempt_id
            ):
                raise CheckpointIdentityMismatchError(
                    "Checkpoint identity or expected generation attempt "
                    "does not match the supersede request."
                )

            entities: dict[str, GenerationEntityCheckpoint] = {}

            for entity_name, entity in manifest.entities.items():
                finalization = entity.finalization

                if (
                    finalization.status
                    == GenerationFinalizationStatus.IN_PROGRESS
                ):
                    finalization = GenerationFinalization(
                        status=GenerationFinalizationStatus.PENDING,
                    )

                entities[entity_name] = GenerationEntityCheckpoint(
                    target_rows=entity.target_rows,
                    chunks=entity.chunks,
                    finalization=finalization,
                )

            updated = self._updated_manifest(
                manifest,
                entities=entities,
                attempt_id=new_attempt_id,
            )

            self._write_locked(path, updated)
            return updated

    def validate_identity(
        self,
        *,
        data_model_id: str,
        job_id: str,
        specification_hash: str,
        seed: int,
        chunk_size: int,
        algorithm_version: str,
        attempt_id: str,
    ) -> None:
        """Validate every immutable generation identity component."""

        manifest = self.get(data_model_id, job_id)

        if manifest is None:
            raise CheckpointValidationError(
                f"Checkpoint does not exist for job '{job_id}'."
            )

        expected = {
            "data_model_id": data_model_id,
            "job_id": job_id,
            "specification_hash": specification_hash.lower(),
            "seed": seed,
            "chunk_size": chunk_size,
            "algorithm_version": algorithm_version,
            "attempt_id": attempt_id,
        }

        actual = {
            "data_model_id": manifest.data_model_id,
            "job_id": manifest.job_id,
            "specification_hash": manifest.specification_hash,
            "seed": manifest.seed,
            "chunk_size": manifest.chunk_size,
            "algorithm_version": manifest.algorithm_version,
            "attempt_id": manifest.attempt_id,
        }

        mismatches = [
            key
            for key, value in expected.items()
            if actual[key] != value
        ]

        if mismatches:
            raise CheckpointIdentityMismatchError(
                "Checkpoint identity mismatch in: "
                + ", ".join(mismatches)
            )
