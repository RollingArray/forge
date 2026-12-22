"""Generation Resume Intent Reconciliation

Author:
-------
Ranjoy Sen

Purpose:
--------
Reconciles durable resume intent with persisted generation job and checkpoint state.

Responsibilities:
-----------------
- Inspect persisted resume intent under the execution lease.
- Reconcile job status with checkpoint and preparation state.
- Update durable resume state and lifecycle information.
- Preserve consistency when resuming interrupted generation work."""

from datetime import datetime, timezone

from app.models.generation_model import (
    GenerationJobRecord,
    GenerationJobStatus,
    GenerationPreparationPhase,
)
from app.models.generation_persistence import GenerationCheckpointManifest


class GenerationServiceResumeReconciliationMixin:
    def _reconcile_resume_intent_under_lease(
            self,
            *,
            data_model_id: str,
            job: GenerationJobRecord,
            specification: dict,
            final_status: GenerationJobStatus,
        ) -> GenerationCheckpointManifest:
            """Finish a durable resume transition while holding the execution lease.

            The job record retains the previous attempt ID and resume intent
            until the checkpoint has been verified under the new attempt.
            """

            resumable_source_statuses = {
                GenerationJobStatus.INTERRUPTED,
                GenerationJobStatus.FAILED,
                GenerationJobStatus.PARTIALLY_COMPLETED,
                GenerationJobStatus.PAUSED,
                GenerationJobStatus.CANCELLED,
            }
            if job.status not in resumable_source_statuses:
                raise ValueError(
                    "A resume intent can only be reconciled for an "
                    "INTERRUPTED, FAILED, PARTIALLY_COMPLETED, PAUSED, "
                    "or CANCELLED job."
                )

            intent = job.resume_intent
            if intent is None:
                raise ValueError("Interrupted job has no resume intent.")

            if job.attempt_id != intent.previous_attempt_id:
                raise ValueError(
                    "Resume intent previous attempt does not match the job record."
                )

            if final_status not in {
                GenerationJobStatus.PREPARING,
                GenerationJobStatus.INTERRUPTED,
            }:
                raise ValueError("Unsupported final status for resume recovery.")

            manifest = self._checkpoint_store.get(
                data_model_id=data_model_id,
                job_id=job.job_id,
            )

            if manifest is None:
                raise ValueError(
                    f"Cannot resume job '{job.job_id}': checkpoint is missing."
                )

            if manifest.attempt_id not in {
                intent.previous_attempt_id,
                intent.new_attempt_id,
            }:
                raise ValueError(
                    "Checkpoint attempt does not match either side of the "
                    "persisted resume intent."
                )

            # Verify the old checkpoint before supersession, or verify the
            # already-superseded checkpoint if a previous process crashed
            # after the checkpoint write.
            self._validate_recovery_checkpoint(
                data_model_id=data_model_id,
                job=job,
                specification=specification,
                expected_attempt_id=manifest.attempt_id,
            )

            if manifest.attempt_id == intent.previous_attempt_id:
                self._checkpoint_store.supersede_attempt(
                    data_model_id=data_model_id,
                    job_id=job.job_id,
                    expected_attempt_id=intent.previous_attempt_id,
                    new_attempt_id=intent.new_attempt_id,
                )

            # Always re-read and fully validate the new authoritative checkpoint.
            new_manifest = self._validate_recovery_checkpoint(
                data_model_id=data_model_id,
                job=job,
                specification=specification,
                expected_attempt_id=intent.new_attempt_id,
            )

            # Preserve the durable intent state in memory if the final job write
            # fails. The checkpoint may already have moved to the new attempt.
            snapshot = job.model_copy(deep=True)

            try:
                job.attempt_id = intent.new_attempt_id
                job.resume_intent = None
                job.preparation_phase = (
                    GenerationPreparationPhase.CHECKPOINT_READY
                )
                job.status = final_status
                job.started_at = datetime.now(timezone.utc)
                job.completed_at = None
                job.error = None

                self._apply_manifest_progress_to_job(
                    job=job,
                    manifest=new_manifest,
                )

                self._job_store.save(job)
                self._jobs[job.job_id] = job

            except Exception:
                job.__dict__.clear()
                job.__dict__.update(snapshot.__dict__)
                self._jobs[job.job_id] = job
                raise

            return new_manifest
