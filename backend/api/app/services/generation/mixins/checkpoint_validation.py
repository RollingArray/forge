"""Generation Checkpoint Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates and initializes durable checkpoints for generation jobs.

Responsibilities:
-----------------
- Create the initial generation checkpoint when required.
- Validate recovery checkpoints against the current generation contract.
- Check algorithm version and specification integrity.
- Verify persisted preparation and finalization state."""

from __future__ import annotations
from app.constants.generation import GENERATION_ALGORITHM_VERSION
from app.models.generation_persistence import GenerationCheckpointManifest, GenerationFinalizationStatus
from app.models.generation_model import GenerationJobRecord, GenerationPreparationPhase
from app.services.generation.persistence.checkpoint_store import compute_specification_hash

class GenerationServiceCheckpointValidationMixin:

    def _ensure_initial_checkpoint(self, *, data_model_id: str, job: GenerationJobRecord, specification: dict) -> GenerationCheckpointManifest:
        """Create or validate the checkpoint for an initial preparation.

        CHECKPOINT_PENDING permits create-only initialization when the
        checkpoint is absent. An existing checkpoint is always validated.
        CHECKPOINT_READY requires an existing valid checkpoint.
        """
        if job.data_model_id != data_model_id:
            raise ValueError('Persisted generation job belongs to a different data model.')
        if not job.attempt_id:
            raise ValueError('Cannot prepare a checkpoint without a persisted attempt ID.')
        phase = job.preparation_phase
        if phase not in (GenerationPreparationPhase.CHECKPOINT_PENDING, GenerationPreparationPhase.CHECKPOINT_READY):
            raise ValueError('Cannot recover initial preparation without a valid preparation phase.')
        manifest = self._checkpoint_store.get(data_model_id=data_model_id, job_id=job.job_id)
        if manifest is None:
            if phase == GenerationPreparationPhase.CHECKPOINT_READY:
                raise ValueError(f"Job '{job.job_id}' is marked CHECKPOINT_READY, but its checkpoint is missing.")
            plan = self._generation_planner.build(specification=specification)
            plan_targets = {entity.entity_name: entity.target_rows for entity in plan.entities}
            job_targets = {entity.entity_name: entity.target_rows for entity in job.entities}
            if plan_targets != job_targets:
                raise ValueError('Generation plan targets do not match persisted job targets.')
            if job.total_target_rows != sum(job_targets.values()):
                raise ValueError('Persisted job aggregate target rows are inconsistent.')
            if not job.entities:
                raise ValueError('Cannot initialize a checkpoint without generation entities.')
            chunk_size = job.entities[0].chunk_size
            if not isinstance(chunk_size, int) or isinstance(chunk_size, bool) or chunk_size <= 0 or any((entity.chunk_size != chunk_size for entity in job.entities)):
                raise ValueError('All generation entities must use the same positive chunk size.')
            generation = specification.get('generation') or {}
            seed = generation.get('seed', 42)
            self._checkpoint_store.initialize(data_model_id=job.data_model_id, job_id=job.job_id, specification=specification, seed=seed, chunk_size=chunk_size, algorithm_version=GENERATION_ALGORITHM_VERSION, attempt_id=job.attempt_id, entity_targets=job_targets)
        manifest = self._validate_recovery_checkpoint(data_model_id=data_model_id, job=job, specification=specification)
        if phase == GenerationPreparationPhase.CHECKPOINT_PENDING:
            previous_phase = job.preparation_phase
            job.preparation_phase = GenerationPreparationPhase.CHECKPOINT_READY
            try:
                self._job_store.save(job)
            except Exception:
                job.preparation_phase = previous_phase
                raise
            self._jobs[job.job_id] = job
        return manifest

    def _validate_recovery_checkpoint(self, *, data_model_id: str, job: GenerationJobRecord, specification: dict, expected_attempt_id: str | None=None) -> GenerationCheckpointManifest:
        """Validate the authoritative v2 manifest and committed artifacts.

        This method is read-only. It never repairs, deletes, or rewrites
        checkpoint state or published artifacts.
        """
        if job.data_model_id != data_model_id:
            raise ValueError('Persisted generation job belongs to a different data model.')
        checkpoint_attempt_id = expected_attempt_id if expected_attempt_id is not None else job.attempt_id
        if not checkpoint_attempt_id:
            raise ValueError('Persisted generation job has no attempt ID; its checkpoint cannot be safely validated.')
        manifest = self._checkpoint_store.get(data_model_id=data_model_id, job_id=job.job_id)
        if manifest is None:
            raise ValueError(f"Cannot recover job '{job.job_id}': checkpoint is missing.")
        seed = (specification.get('generation') or {}).get('seed', 42)
        self._checkpoint_store.validate_identity(data_model_id=data_model_id, job_id=job.job_id, specification_hash=compute_specification_hash(specification), seed=seed, chunk_size=manifest.chunk_size, algorithm_version=GENERATION_ALGORITHM_VERSION, attempt_id=checkpoint_attempt_id)
        if any((entity.chunk_size != manifest.chunk_size for entity in job.entities)):
            raise ValueError('Persisted generation job and checkpoint must use the same positive chunk size.')
        plan = self._generation_planner.build(specification=specification)
        plan_targets = {entity.entity_name: entity.target_rows for entity in plan.entities}
        job_targets = {entity.entity_name: entity.target_rows for entity in job.entities}
        manifest_targets = {name: entity.target_rows for name, entity in manifest.entities.items()}
        if len(job_targets) != len(job.entities):
            raise ValueError('Persisted job contains duplicate entity names.')
        if plan_targets != job_targets:
            raise ValueError('Rebuilt generation plan does not match persisted job targets.')
        if plan_targets != manifest_targets:
            raise ValueError('Generation plan targets do not match checkpoint manifest.')
        if job.total_target_rows != sum(plan_targets.values()):
            raise ValueError('Persisted job aggregate target rows are inconsistent.')
        for entity_name, entity_checkpoint in manifest.entities.items():
            for chunk in entity_checkpoint.chunks:
                self._checkpoint_store.verify_artifact(data_model_id=data_model_id, job_id=job.job_id, artifact=chunk.artifact)
            if entity_checkpoint.finalization.status == GenerationFinalizationStatus.COMMITTED:
                output = entity_checkpoint.finalization.output
                if output is None:
                    raise ValueError(f"Committed finalization for '{entity_name}' has no output evidence.")
                self._checkpoint_store.verify_artifact(data_model_id=data_model_id, job_id=job.job_id, artifact=output)
        return manifest
