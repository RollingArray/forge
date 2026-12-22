"""File: checkpoint_finalization.py

Checkpoint Finalization

Author:
-------
Ranjoy Sen

Purpose:
--------
Transactional entity finalization operations.

Responsibilities:
-----------------
- Begin finalization after target rows are committed.
- Verify consolidated output artifact evidence.
- Commit finalization state transactionally.
"""
from __future__ import annotations

from ._checkpoint_support import *


class CheckpointFinalizationMixin:


    def begin_finalization(
        self,
        *,
        data_model_id: str,
        job_id: str,
        attempt_id: str,
        entity_name: str,
    ) -> GenerationCheckpointManifest:
        """Begin finalization only after all target rows are committed."""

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
                or manifest.attempt_id != attempt_id
            ):
                raise CheckpointIdentityMismatchError(
                    "Checkpoint identity or generation attempt does not "
                    "match the requested operation."
                )

            entity = manifest.entities.get(entity_name)
            if entity is None:
                raise CheckpointValidationError(
                    f"Unknown checkpoint entity '{entity_name}'."
                )

            status = entity.finalization.status

            if status == GenerationFinalizationStatus.COMMITTED:
                return manifest

            if status == GenerationFinalizationStatus.IN_PROGRESS:
                return manifest

            if entity.committed_rows != entity.target_rows:
                raise CheckpointValidationError(
                    f"Cannot finalize '{entity_name}': "
                    f"{entity.committed_rows}/{entity.target_rows} rows committed."
                )

            updated_entity = GenerationEntityCheckpoint(
                target_rows=entity.target_rows,
                chunks=entity.chunks,
                finalization=GenerationFinalization(
                    status=GenerationFinalizationStatus.IN_PROGRESS,
                ),
            )

            entities = dict(manifest.entities)
            entities[entity_name] = updated_entity

            updated = self._updated_manifest(
                manifest,
                entities=entities,
            )
            self._write_locked(path, updated)

            return updated

    def commit_finalization(
        self,
        *,
        data_model_id: str,
        job_id: str,
        attempt_id: str,
        entity_name: str,
        output: GenerationArtifactEvidence,
    ) -> GenerationCheckpointManifest:
        """Commit verified consolidated-output evidence."""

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
                or manifest.attempt_id != attempt_id
            ):
                raise CheckpointIdentityMismatchError(
                    "Checkpoint identity or generation attempt does not "
                    "match the requested operation."
                )

            entity = manifest.entities.get(entity_name)
            if entity is None:
                raise CheckpointValidationError(
                    f"Unknown checkpoint entity '{entity_name}'."
                )

            current = entity.finalization

            if current.status == GenerationFinalizationStatus.COMMITTED:
                if current.output == output:
                    self._verify_artifact(
                        data_model_id=data_model_id,
                        job_id=job_id,
                        artifact=output,
                    )
                    return manifest

                raise CheckpointValidationError(
                    f"Finalization for '{entity_name}' is already committed "
                    "with different evidence."
                )

            if current.status != GenerationFinalizationStatus.IN_PROGRESS:
                raise CheckpointValidationError(
                    f"Finalization for '{entity_name}' has not begun."
                )

            if entity.committed_rows != entity.target_rows:
                raise CheckpointValidationError(
                    f"Cannot commit finalization for '{entity_name}': "
                    "target rows are not fully committed."
                )

            self._verify_artifact(
                data_model_id=data_model_id,
                job_id=job_id,
                artifact=output,
            )

            updated_entity = GenerationEntityCheckpoint(
                target_rows=entity.target_rows,
                chunks=entity.chunks,
                finalization=GenerationFinalization(
                    status=GenerationFinalizationStatus.COMMITTED,
                    output=output,
                ),
            )

            entities = dict(manifest.entities)
            entities[entity_name] = updated_entity

            updated = self._updated_manifest(
                manifest,
                entities=entities,
            )
            self._write_locked(path, updated)

            return updated
