"""Fresh Generation Job Preparation

Author:
-------
Ranjoy Sen

Purpose:
--------
Prepares newly created generation jobs for execution.

Responsibilities:
-----------------
- Prepare a created job under the execution lease.
- Initialize the generation preparation lifecycle.
- Compute and persist the specification integrity hash.
- Update preparation state before execution begins."""

from datetime import datetime, timezone

from app.models.generation_model import (
    GenerationJobStatus,
    GenerationPreparationPhase,
)
from app.services.generation.persistence.checkpoint_store import compute_specification_hash


class GenerationServiceStartMixin:
    """Prepare newly created generation jobs for execution."""

    def _prepare_created_job_under_lease(
        self,
        *,
        data_model_id: str,
        job_id: str,
        job,
        worker_key: tuple[str, str],
        _uuid_factory,
    ):
        """Validate and prepare a fresh job while its lease is held."""
        snapshot = self._get_job_input_snapshot(
            data_model_id=data_model_id,
            job_id=job_id,
        )

        live_specification = self._specification_service.get_specification(
            data_model_id=data_model_id,
        )
        if live_specification is None:
            raise ValueError(
                "Cannot start generation: the current data model "
                "specification is unavailable. The job remains CREATED."
            )

        live_specification_hash = compute_specification_hash(
            live_specification
        )
        if live_specification_hash != snapshot.specification_hash:
            raise ValueError(
                "Cannot start generation: the data model has changed since "
                "this job was created. The job remains CREATED. Create a "
                "new generation job to use the updated specification."
            )

        specification = snapshot.specification
        self._validate_specification(specification)

        with self._worker_lock:
            if worker_key in self._active_workers:
                raise ValueError(
                    f"Generation job '{job_id}' already has a scheduled "
                    "or active worker."
                )
            self._active_workers.add(worker_key)

        previous_status = job.status
        previous_attempt_id = job.attempt_id
        previous_started_at = job.started_at
        previous_preparation_phase = job.preparation_phase

        attempt_id = _uuid_factory().hex

        job.status = GenerationJobStatus.PREPARING
        job.attempt_id = attempt_id
        job.preparation_phase = (
            GenerationPreparationPhase.CHECKPOINT_PENDING
        )
        job.started_at = datetime.now(timezone.utc)
        job.completed_at = None
        job.error = None

        try:
            # PREPARING must be durable before checkpoint initialization.
            self._job_store.save(job)
        except Exception:
            with self._worker_lock:
                self._active_workers.discard(worker_key)

            job.status = previous_status
            job.attempt_id = previous_attempt_id
            job.started_at = previous_started_at
            job.preparation_phase = previous_preparation_phase
            raise

        try:
            self._ensure_initial_checkpoint(
                data_model_id=data_model_id,
                job=job,
                specification=specification,
            )

        except Exception as exc:
            job.status = GenerationJobStatus.FAILED
            job.error = str(exc)
            job.completed_at = datetime.now(timezone.utc)

            try:
                self._job_store.save(job)
            finally:
                with self._worker_lock:
                    self._active_workers.discard(worker_key)

            self._publish_terminal_event(job)
            return job

        self._jobs[job.job_id] = job
        return job
