"""Generation Checkpoint Progress Projection

Author:
-------
Ranjoy Sen

Purpose:
--------
Projects persisted checkpoint manifest state into generation job progress.

Responsibilities:
-----------------
- Apply manifest progress to persisted job records.
- Restore job progress from checkpoint manifests.
- Determine whether checkpoints contain unfinished work.
- Reconcile checkpoint state during generation recovery."""

from __future__ import annotations
from math import ceil
from app.models.generation_persistence import GenerationCheckpointManifest, GenerationFinalizationStatus
from app.models.generation_model import GenerationChunkProgress, GenerationEntityStatus, GenerationJobRecord

class GenerationServiceCheckpointProjectionMixin:

    def _apply_manifest_progress_to_job(self, *, job: GenerationJobRecord, manifest: GenerationCheckpointManifest) -> None:
        """Rebuild the in-memory job projection from verified manifest evidence.

        This method does not persist the job or modify checkpoint state.
        """
        if job.data_model_id != manifest.data_model_id or job.job_id != manifest.job_id:
            raise ValueError('Job identity does not match the checkpoint manifest.')
        if job.attempt_id != manifest.attempt_id:
            raise ValueError('Job attempt ID does not match the checkpoint manifest.')
        if any((entity.chunk_size != manifest.chunk_size for entity in job.entities)):
            raise ValueError('Job and checkpoint chunk sizes do not match.')
        if set((entity.entity_name for entity in job.entities)) != set(manifest.entities):
            raise ValueError('Job entities do not match checkpoint manifest entities.')
        for entity in job.entities:
            entity_checkpoint = manifest.entities[entity.entity_name]
            if entity_checkpoint.target_rows != entity.target_rows:
                raise ValueError(f"Checkpoint target rows do not match for '{entity.entity_name}'.")
            entity.generated_rows = entity_checkpoint.committed_rows
            entity.completed_chunks = len(entity_checkpoint.chunks)
            entity.total_chunks = ceil(entity.target_rows / manifest.chunk_size) if entity.target_rows > 0 else 0
            entity.chunks = [GenerationChunkProgress(chunk_number=chunk.chunk_number, target_rows=chunk.row_count, generated_rows=chunk.row_count, status=GenerationEntityStatus.COMPLETED) for chunk in entity_checkpoint.chunks]
            entity.elapsed_seconds = None
            entity.peak_memory_mb = None
            entity.throughput_rows_per_second = None
            entity.vocabulary_semantic_calls = []
            if entity_checkpoint.finalization.status == GenerationFinalizationStatus.COMMITTED:
                entity.status = GenerationEntityStatus.COMPLETED
            elif entity_checkpoint.committed_rows > 0:
                entity.status = GenerationEntityStatus.RUNNING
            else:
                entity.status = GenerationEntityStatus.NOT_STARTED
        job.total_generated_rows = sum((entity.generated_rows for entity in job.entities))
        job.progress = job.total_generated_rows / job.total_target_rows if job.total_target_rows > 0 else 1.0

    def _restore_job_progress_from_manifest(self, *, job: GenerationJobRecord, manifest: GenerationCheckpointManifest) -> None:
        """Rebuild and persist the job projection from verified evidence."""
        self._apply_manifest_progress_to_job(job=job, manifest=manifest)
        self._job_store.save(job)
        self._jobs[job.job_id] = job

    @staticmethod
    def _checkpoint_has_unfinished_work(manifest: GenerationCheckpointManifest) -> bool:
        """Return whether any entity still needs generation or finalization.

        Callers must validate the checkpoint and its committed artifacts
        before relying on this result.
        """
        return any((entity_checkpoint.committed_rows < entity_checkpoint.target_rows or entity_checkpoint.finalization.status != GenerationFinalizationStatus.COMMITTED for entity_checkpoint in manifest.entities.values()))

    def _reconcile_recovery_checkpoint(self, *, data_model_id: str, job: GenerationJobRecord, specification: dict) -> GenerationCheckpointManifest:
        """Compatibility wrapper for validation and projection restoration."""
        manifest = self._validate_recovery_checkpoint(data_model_id=data_model_id, job=job, specification=specification)
        self._restore_job_progress_from_manifest(job=job, manifest=manifest)
        return manifest
