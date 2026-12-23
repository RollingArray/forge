"""
File: execution.py
Title: Generation Job Execution

Author:
-------
Ranjoy Sen

Purpose:
--------
Execute generation jobs and record their persisted terminal outcomes.

Responsibilities:
-----------------
- Run generation jobs using the shared generation service.
- Inspect persisted job status after execution.
- Record completed, partially completed, and failed generation activity.
"""

from app.constants.activity import ActivityType
from app.models.generation_model import GenerationJobStatus

from . import dependencies


def _execute_generation_job_and_record_activity(
    data_model_id: str,
    job_id: str,
    attempt_id: str,
    actor_user_id: str,
) -> None:
    """Execute a generation job and record its persisted terminal outcome."""

    try:
        dependencies.generation_service.execute_job(data_model_id, job_id, attempt_id=attempt_id)
    except Exception:
        # The worker normally persists its own terminal status. If an
        # unexpected exception escapes, inspect that persisted status rather
        # than manufacturing a completion or failure activity.
        pass

    job = dependencies.generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )
    if job is None:
        return

    terminal_types = {
        GenerationJobStatus.COMPLETED,
        GenerationJobStatus.PARTIALLY_COMPLETED,
        GenerationJobStatus.FAILED,
    }
    if job.status not in terminal_types:
        return

    data_model = dependencies.data_model_repository.get_by_id_any(data_model_id)
    if data_model is None:
        return

    is_failed = job.status == GenerationJobStatus.FAILED
    is_partial = job.status == GenerationJobStatus.PARTIALLY_COMPLETED

    activity_type = (
        ActivityType.GENERATION_FAILED
        if is_failed
        else ActivityType.GENERATION_PARTIALLY_COMPLETED
        if is_partial
        else ActivityType.GENERATION_COMPLETED
    )
    title = (
        "Generation failed"
        if is_failed
        else "Generation partially completed"
        if is_partial
        else "Generation completed"
    )
    description = (
        f"Generation for data model '{data_model.name}' "
        f"{'failed' if is_failed else 'partially completed' if is_partial else 'completed'}: "
        f"{job.total_generated_rows} of {job.total_target_rows} rows generated."
    )

    dependencies.activity_service.record(
        owner_user_id=data_model.owner_user_id,
        actor_user_id=actor_user_id,
        activity_type=activity_type,
        title=title,
        description=description,
        data_model_id=data_model_id,
        job_id=job.job_id,
        metadata={
            "status": job.status.value,
            "generated_rows": job.total_generated_rows,
            "requested_rows": job.total_target_rows,
            "progress": job.progress,
            "elapsed_seconds": job.elapsed_seconds,
            "error": job.error,
        },
    )
