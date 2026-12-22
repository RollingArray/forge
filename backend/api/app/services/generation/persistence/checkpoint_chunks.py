"""File: checkpoint_chunks.py

Checkpoint Chunks

Author:
-------
Ranjoy Sen

Purpose:
--------
Transactional checkpoint chunk operations.

Responsibilities:
-----------------
- Commit chunk evidence transactionally and idempotently.
- Retrieve entity checkpoint state and committed rows.
- Check whether a chunk has already been committed.
"""
from __future__ import annotations

from ._checkpoint_support import *


class CheckpointChunkMixin:


    def commit_chunk(
        self,
        *,
        data_model_id: str,
        job_id: str,
        attempt_id: str,
        entity_name: str,
        chunk_number: int,
        row_start: int,
        row_count: int,
        artifact: GenerationArtifactEvidence,
    ) -> GenerationCheckpointManifest:
        """Commit verified chunk evidence transactionally and idempotently."""

        path = self._checkpoint_path(data_model_id, job_id)

        with generation_file_lock(path):
            manifest = self._read_locked(path)

            if manifest is None:
                raise CheckpointValidationError(
                    f"Cannot commit a chunk without a checkpoint for '{job_id}'."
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

            self._verify_artifact(
                data_model_id=data_model_id,
                job_id=job_id,
                artifact=artifact,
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
                same_evidence = (
                    existing.row_start == row_start
                    and existing.row_count == row_count
                    and existing.artifact == artifact
                )

                if same_evidence:
                    return manifest

                raise CheckpointValidationError(
                    f"Chunk {chunk_number} for entity '{entity_name}' "
                    "is already committed with different evidence."
                )

            if entity.finalization.status != GenerationFinalizationStatus.PENDING:
                raise CheckpointValidationError(
                    f"Cannot commit a new chunk for '{entity_name}' "
                    "after finalization has started."
                )

            try:
                chunk = GenerationChunkEvidence(
                    chunk_number=chunk_number,
                    row_start=row_start,
                    row_count=row_count,
                    artifact=artifact,
                    committed_at=utc_now(),
                )

                updated_entity = GenerationEntityCheckpoint(
                    target_rows=entity.target_rows,
                    chunks=sorted(
                        [*entity.chunks, chunk],
                        key=lambda item: item.chunk_number,
                    ),
                    finalization=entity.finalization,
                )
            except ValidationError as exc:
                raise CheckpointValidationError(
                    f"Invalid chunk commit for '{entity_name}': {exc}"
                ) from exc

            entities = dict(manifest.entities)
            entities[entity_name] = updated_entity

            updated = self._updated_manifest(
                manifest,
                entities=entities,
            )
            self._write_locked(path, updated)

            return updated

    def get_entity_state(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
    ) -> GenerationEntityCheckpoint:
        manifest = self.get(data_model_id, job_id)

        if manifest is None:
            raise CheckpointValidationError(
                f"Checkpoint does not exist for job '{job_id}'."
            )

        entity = manifest.entities.get(entity_name)
        if entity is None:
            raise CheckpointValidationError(
                f"Unknown checkpoint entity '{entity_name}'."
            )

        return entity

    def get_committed_rows(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
    ) -> int:
        manifest = self.get(data_model_id, job_id)

        if manifest is None:
            return 0

        entity = manifest.entities.get(entity_name)
        if entity is None:
            raise CheckpointValidationError(
                f"Unknown checkpoint entity '{entity_name}'."
            )

        return entity.committed_rows

    def is_chunk_committed(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        chunk_number: int,
    ) -> bool:
        if (
            not isinstance(chunk_number, int)
            or isinstance(chunk_number, bool)
            or chunk_number < 1
        ):
            raise ValueError("chunk_number must be a positive integer.")

        manifest = self.get(data_model_id, job_id)

        if manifest is None:
            return False

        entity = manifest.entities.get(entity_name)
        if entity is None:
            return False

        return any(
            chunk.chunk_number == chunk_number
            for chunk in entity.chunks
        )
