"""Existing Generation Job Resume Preparation

Author:
-------
Ranjoy Sen

Purpose:
--------
Prepares existing generation jobs for resume and recovery.

Responsibilities:
-----------------
- Resume an existing generation job under the execution lease.
- Reconcile persisted job and lifecycle state before execution.
- Prepare resume intent and recovery state.
- Maintain consistent job identifiers and preparation state."""

from uuid import uuid4

from app.models.generation_model import (
    GenerationJobRecord,
    GenerationJobStatus,
    GenerationLifecyclePhase,
    GenerationPreparationPhase,
    GenerationResumeIntent,
)


class GenerationServiceStartRecoveryMixin:
    def _resume_existing_job_under_lease(
        self,
        *,
        data_model_id: str,
        job_id: str,
        job: GenerationJobRecord,
        worker_key: tuple[str, str],
        _uuid_factory=None,
    ) -> GenerationJobRecord:
        """Resume an existing job using its durable checkpoint evidence."""
        snapshot = self._get_job_input_snapshot(
            data_model_id=data_model_id,
            job_id=job_id,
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

        try:
            if job.resume_intent is None:
                # Validate all existing evidence before recording an
                # intention to supersede the current attempt.
                manifest = self._validate_recovery_checkpoint(
                    data_model_id=data_model_id,
                    job=job,
                    specification=specification,
                )

                if (
                    job.lifecycle_phase
                    == GenerationLifecyclePhase.FINALIZING
                ):
                    if self._checkpoint_has_unfinished_work(manifest):
                        raise ValueError(
                            "A FINALIZING job has unfinished checkpoint "
                            "work. Refusing to supersede its attempt."
                        )

                    snapshot = job.model_copy(deep=True)

                    try:
                        self._apply_manifest_progress_to_job(
                            job=job,
                            manifest=manifest,
                        )
                        job.status = GenerationJobStatus.PREPARING
                        job.preparation_phase = (
                            GenerationPreparationPhase.CHECKPOINT_READY
                        )
                        job.completed_at = None
                        job.error = None

                        # Retain lifecycle phase, attempt ID and checkpoint.
                        self._job_store.save(job)
                        self._jobs[job.job_id] = job

                    except Exception:
                        job.__dict__.clear()
                        job.__dict__.update(snapshot.__dict__)
                        self._jobs[job.job_id] = job
                        raise

                    return job

                if not self._checkpoint_has_unfinished_work(manifest):
                    raise ValueError(
                        f"Generation job '{job_id}' has no unfinished "
                        "work to resume. Its checkpoint shows that all "
                        "entities are finalized. Review the existing "
                        "generation results instead."
                    )

                if not job.attempt_id:
                    raise ValueError(
                        "Cannot resume a job without an existing "
                        "attempt ID."
                    )

                snapshot = job.model_copy(deep=True)

                job.resume_intent = GenerationResumeIntent(
                    previous_attempt_id=job.attempt_id,
                    new_attempt_id=(_uuid_factory or uuid4)().hex,
                )

                try:
                    # This durable write must precede checkpoint
                    # supersession.
                    self._job_store.save(job)
                    self._jobs[job.job_id] = job
                except Exception:
                    job.__dict__.clear()
                    job.__dict__.update(snapshot.__dict__)
                    self._jobs[job.job_id] = job
                    raise

            self._reconcile_resume_intent_under_lease(
                data_model_id=data_model_id,
                job=job,
                specification=specification,
                final_status=GenerationJobStatus.PREPARING,
            )

            return job

        except Exception:
            with self._worker_lock:
                self._active_workers.discard(worker_key)
            raise
