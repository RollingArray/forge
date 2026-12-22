"""Interrupted Generation Job Recovery

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates recovery of generation jobs interrupted before reaching a terminal state.

Responsibilities:
-----------------
- Find generation jobs that require recovery.
- Acquire the execution lease and job transition lock.
- Coordinate recovery using persisted checkpoint state.
- Handle recovery lock timeouts and lifecycle transitions."""

from pathlib import Path

from app.repositories.file_lock import FileLockTimeout
from app.services.generation.execution.lease import generation_execution_lease
from app.services.generation.execution.job_transition import generation_job_transition_lock
from app.models.generation_model import (
    GenerationJobStatus,
    GenerationLifecyclePhase,
)
from app.models.generation_persistence import GenerationCheckpointManifest

class GenerationServiceRecoveryMixin:
    def recover_interrupted_jobs(self, *, _execution_lease=None) -> int:
        """Recover stranded jobs and reconcile durable resume intents."""

        recovered = 0
        lease_factory = _execution_lease or generation_execution_lease

        for persisted_job in self._job_store.list_recoverable():
            try:
                data_model_id = persisted_job.data_model_id
                job_id = persisted_job.job_id

                job_directory = (
                    Path(__file__).resolve().parents[2]
                    / "data"
                    / "data_model"
                    / data_model_id
                    / "generation"
                    / job_id
                )

                with lease_factory(
                    job_directory,
                    timeout=0.0,
                ):
                    job = self._get_or_load_job(
                        data_model_id=data_model_id,
                        job_id=job_id,
                    )

                    if job is None:
                        continue

                    pending_resume = (
                        job.status in {
                            GenerationJobStatus.INTERRUPTED,
                            GenerationJobStatus.FAILED,
                            GenerationJobStatus.PARTIALLY_COMPLETED,
                            GenerationJobStatus.PAUSED,
                            GenerationJobStatus.CANCELLED,
                        }
                        and job.resume_intent is not None
                    )

                    if not pending_resume and job.status not in {
                        GenerationJobStatus.PREPARING,
                        GenerationJobStatus.RUNNING,
                    }:
                        continue

                    snapshot = self._get_job_input_snapshot(
                        data_model_id=data_model_id,
                        job_id=job_id,
                    )
                    specification = snapshot.specification
                    self._validate_specification(specification)

                    if pending_resume:
                        self._reconcile_resume_intent_under_lease(
                            data_model_id=data_model_id,
                            job=job,
                            specification=specification,
                            final_status=GenerationJobStatus.INTERRUPTED,
                        )
                        recovered += 1
                        continue

                    if job.status == GenerationJobStatus.PREPARING:
                        self._ensure_initial_checkpoint(
                            data_model_id=data_model_id,
                            job=job,
                            specification=specification,
                        )

                    manifest = self._reconcile_recovery_checkpoint(
                        data_model_id=data_model_id,
                        job=job,
                        specification=specification,
                    )

                    job_directory = self._job_store._job_path(
                        data_model_id,
                        job_id,
                    ).parent

                    with generation_job_transition_lock(job_directory):
                        # Reload authoritative state after acquiring the lock.
                        current_job = self._job_store.get(
                            data_model_id=data_model_id,
                            job_id=job_id,
                        )

                        if current_job is None:
                            continue

                        if current_job.status not in {
                            GenerationJobStatus.PREPARING,
                            GenerationJobStatus.RUNNING,
                        }:
                            continue

                        if (
                            current_job.lifecycle_phase
                            == GenerationLifecyclePhase.FINALIZING
                            and self._checkpoint_has_unfinished_work(manifest)
                        ):
                            raise ValueError(
                                "A FINALIZING job has unfinished checkpoint "
                                "work. Recovery will not alter its attempt."
                            )

                        # Rebuild projection from verified manifest evidence.
                        # Artifact verification happened before taking this lock.
                        if isinstance(manifest, GenerationCheckpointManifest):
                            self._apply_manifest_progress_to_job(
                                job=current_job,
                                manifest=manifest,
                            )

                        control_applied = self._consume_recovery_control_requests(
                            data_model_id=data_model_id,
                            job_id=job_id,
                            current_job=current_job,
                        )
                        if not control_applied:
                            previous_status = current_job.status
                            previous_error = current_job.error

                            current_job.status = GenerationJobStatus.INTERRUPTED
                            current_job.error = None

                            try:
                                self._job_store.save(current_job)
                            except Exception:
                                current_job.status = previous_status
                                current_job.error = previous_error
                                raise

                        self._jobs[current_job.job_id] = current_job
                        recovered += 1

            except FileLockTimeout:
                continue
            except Exception as exc:
                print(
                    f"Generation recovery skipped job {persisted_job.job_id}: "
                    f"{exc}"
                )

        return recovered
