"""Generation Execution Finalization

Author:
-------
Ranjoy Sen

Purpose:
--------
Handles terminal-state finalization for generation execution.

Responsibilities:
-----------------
- Finalize successful generation results.
- Handle controlled generation stops and cancellations.
- Update terminal job status and lifecycle information.
- Record finalization timestamps and generation log entries."""

from datetime import datetime, timezone

from app.constants.generation_events import GenerationEventType
from app.models.generation_log_model import (
    GenerationLogEntry,
    GenerationLogStage,
    GenerationLogStatus,
)
from app.models.generation_model import GenerationJobStatus


class GenerationServiceExecutionFinalizationMixin:
    """Handle successful and controlled generation termination."""

    def _finalize_generation_result(
        self,
        *,
        job,
        result,
        process,
        peak_memory_bytes,
        _project_generation_entities,
    ) -> None:
        """Persist result metrics, entity progress, logs and terminal event."""
        job.status = result.status
        job.total_generated_rows = result.generated_rows
        job.elapsed_seconds = result.elapsed_seconds
        job.peak_memory_mb = peak_memory_bytes / (1024 * 1024)
        job.progress = (
            result.generated_rows / result.requested_rows
            if result.requested_rows > 0
            else 1.0
        )

        manifest = self._checkpoint_store.get(
            data_model_id=job.data_model_id,
            job_id=job.job_id,
        )

        if manifest is None:
            raise RuntimeError(
                "Checkpoint manifest is missing after generation."
            )

        projected_entities = _project_generation_entities(
            result=result,
            manifest=manifest,
            job=job,
            checkpoint_store=self._checkpoint_store,
        )

        job.entities = projected_entities
        job.total_generated_rows = sum(
            item.committed_rows
            for item in manifest.entities.values()
        )
        job.progress = (
            job.total_generated_rows / job.total_target_rows
            if job.total_target_rows > 0
            else 1.0
        )

        job.completed_at = datetime.now(timezone.utc)

        self._job_store.save(job)

        is_successful_completion = (
            job.status == GenerationJobStatus.COMPLETED
        )
        terminal_stage = (
            GenerationLogStage.COMPLETED
            if is_successful_completion
            else GenerationLogStage.FAILED
        )
        terminal_status = (
            GenerationLogStatus.COMPLETED
            if is_successful_completion
            else GenerationLogStatus.FAILED
        )

        self._generation_log_store.append(
            data_model_id=job.data_model_id,
            job_id=job.job_id,
            entry=GenerationLogEntry(
                sequence=0,
                stage=terminal_stage,
                status=terminal_status,
                generated_rows=job.total_generated_rows,
                elapsed_seconds=job.elapsed_seconds,
                throughput_rows_per_second=(
                    job.total_generated_rows / job.elapsed_seconds
                    if job.elapsed_seconds and job.elapsed_seconds > 0
                    else None
                ),
                peak_memory_mb=job.peak_memory_mb,
                error_type=None,
                error_message=job.error,
            )
        )

        self._publish_terminal_event(job)

    def _handle_generation_control_stop(self, *, job, stop):
        """Reload and publish the authoritative pause/cancel outcome."""
        job.status = stop.status
        job.error = None
        job.completed_at = (
            datetime.now(timezone.utc)
            if stop.status == GenerationJobStatus.CANCELLED
            else None
        )

        # The transition handler already persisted the outcome.
        # Reload the authoritative record instead of saving a stale
        # in-memory projection outside the transition lock.
        persisted_job = self._job_store.get(
            data_model_id=job.data_model_id,
            job_id=job.job_id,
        )
        if persisted_job is None:
            raise RuntimeError(
                "Generation job disappeared after control transition."
            )

        if persisted_job.status != stop.status:
            raise RuntimeError(
                "Persisted generation status does not match the "
                "completed control transition."
            )

        job = persisted_job
        self._jobs[job.job_id] = job

        self._event_broker.publish(
            data_model_id=job.data_model_id,
            job_id=job.job_id,
            event_type=(
                GenerationEventType.GENERATION_PAUSED
                if stop.status == GenerationJobStatus.PAUSED
                else GenerationEventType.GENERATION_CANCELLED
            ),
            data={
                "status": stop.status.value,
                "generated_rows": job.total_generated_rows,
                "progress": job.progress,
            },
        )
        return job
