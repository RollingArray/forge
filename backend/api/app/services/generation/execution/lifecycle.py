"""
File: generation_execution_lifecycle.py
Generation Execution Lifecycle

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates generation control requests and the transition into finalization.

Responsibilities:
-----------------
- Read pending pause and cancellation requests.
- Persist lifecycle transitions before clearing consumed control requests.
- Keep the in-memory job projection aligned with durable state.
"""
from datetime import datetime, timezone

from app.models.generation_model import (
    GenerationJobStatus,
    GenerationLifecyclePhase,
)
from app.services.generation.persistence.job_control_store import (
    GenerationJobControlRequest,
)
from app.services.generation.execution.job_transition import (
    generation_job_transition_lock,
)


def consume_generation_control_or_enter_finalizing(
    *,
    job,
    job_store,
    control_store,
    advance_to_finalizing: bool = False,
):
    job_directory = job_store._job_path(
        job.data_model_id,
        job.job_id,
    ).parent

    consumed_status = None

    with generation_job_transition_lock(job_directory):
        current_job = job_store.get(
            data_model_id=job.data_model_id,
            job_id=job.job_id,
        )

        if current_job is None:
            raise RuntimeError(
                "Generation job disappeared while processing "
                "a lifecycle transition."
            )

        if current_job.status != GenerationJobStatus.RUNNING:
            raise RuntimeError(
                "Generation job is no longer RUNNING during "
                "a lifecycle transition."
            )

        if (
            current_job.lifecycle_phase
            == GenerationLifecyclePhase.GENERATING
        ):
            control_request = control_store.get_request(
                job.data_model_id,
                job.job_id,
            )

            while control_request is not None:
                consumed_status = {
                    GenerationJobControlRequest.PAUSE:
                        GenerationJobStatus.PAUSED,
                    GenerationJobControlRequest.CANCEL:
                        GenerationJobStatus.CANCELLED,
                }[control_request]

                current_job.status = consumed_status
                current_job.error = None
                current_job.completed_at = (
                    datetime.now(timezone.utc)
                    if consumed_status == GenerationJobStatus.CANCELLED
                    else None
                )

                # Persist the outcome before clearing its request.
                job_store.save(current_job)

                cleared = control_store.clear_request_if_matches(
                    job.data_model_id,
                    job.job_id,
                    control_request,
                )

                if cleared:
                    break

                # A newer request may have replaced the observed request.
                control_request = control_store.get_request(
                    job.data_model_id,
                    job.job_id,
                )

            if consumed_status is None and advance_to_finalizing:
                current_job.lifecycle_phase = (
                    GenerationLifecyclePhase.FINALIZING
                )
                job_store.save(current_job)

        elif (
            current_job.lifecycle_phase
            == GenerationLifecyclePhase.FINALIZING
        ):
            # Idempotent when resuming finalization.
            pass

        elif advance_to_finalizing:
            raise RuntimeError(
                "Cannot enter FINALIZING from lifecycle phase "
                f"{current_job.lifecycle_phase!r}."
            )

        if consumed_status is not None or advance_to_finalizing:
            job.__dict__.clear()
            job.__dict__.update(current_job.__dict__)

    return consumed_status
