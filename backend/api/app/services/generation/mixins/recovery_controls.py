"""Generation Recovery Controls

Author:
-------
Ranjoy Sen

Purpose:
--------
Consumes durable pause and cancellation requests while recovering generation jobs.

Responsibilities:
-----------------
- Read persisted job-control requests during recovery.
- Apply pause and cancellation requests to the recovered job.
- Update job status and lifecycle state consistently.
- Record control handling timestamps."""

from datetime import datetime, timezone

from app.models.generation_model import (
    GenerationJobStatus,
    GenerationLifecyclePhase,
)
from app.services.generation.persistence.job_control_store import GenerationJobControlRequest


class GenerationServiceRecoveryControlsMixin:
    def _consume_recovery_control_requests(
        self, *, data_model_id, job_id, current_job
    ):
        control_applied = False

        # Consume durable controls left behind by a crashed
        # worker. Controls are valid only during GENERATING.
        if (
            current_job.status == GenerationJobStatus.RUNNING
            and current_job.lifecycle_phase
            == GenerationLifecyclePhase.GENERATING
        ):
            control_request = self._control_store.get_request(
                data_model_id,
                job_id,
            )

            while control_request is not None:
                requested_status = {
                    GenerationJobControlRequest.PAUSE:
                        GenerationJobStatus.PAUSED,
                    GenerationJobControlRequest.CANCEL:
                        GenerationJobStatus.CANCELLED,
                }[control_request]

                previous_status = current_job.status
                previous_error = current_job.error
                previous_completed_at = current_job.completed_at

                current_job.status = requested_status
                current_job.error = None
                current_job.completed_at = (
                    datetime.now(timezone.utc)
                    if requested_status
                    == GenerationJobStatus.CANCELLED
                    else None
                )

                try:
                    # Persist the outcome before clearing
                    # the request.
                    self._job_store.save(current_job)
                except Exception:
                    # Atomic replacement may have completed
                    # before a later durability operation
                    # failed. Check authoritative state.
                    durable_job = self._job_store.get(
                        data_model_id=data_model_id,
                        job_id=job_id,
                    )
                    if (
                        durable_job is None
                        or durable_job.status != requested_status
                    ):
                        current_job.status = previous_status
                        current_job.error = previous_error
                        current_job.completed_at = (
                            previous_completed_at
                        )
                        raise

                    current_job = durable_job

                cleared = (
                    self._control_store.clear_request_if_matches(
                        data_model_id,
                        job_id,
                        control_request,
                    )
                )
                control_applied = True

                if cleared:
                    break

                # Do not erase a newer request that replaced
                # the one just consumed.
                control_request = self._control_store.get_request(
                    data_model_id,
                    job_id,
                )
        return control_applied
