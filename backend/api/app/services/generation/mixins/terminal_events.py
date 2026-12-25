"""Generation Terminal Events

Author:
-------
Ranjoy Sen

Purpose:
--------
Publishes terminal generation events and optional execution diagnostics.

Responsibilities:
-----------------
- Format terminal event counts for event publication.
- Publish terminal generation events through the service lifecycle.
- Include optional diagnostics with terminal event information.
- Use consistent event payloads for completed or stopped jobs."""

from datetime import datetime, timezone
import logging

from app.constants.generation_events import GenerationEventType
from app.models.generation_model import GenerationJobResponse

logger = logging.getLogger(__name__)


def _format_sse_event_counts(counts: dict[str, int]) -> str:
    purposes = {
        GenerationEventType.GENERATION_STARTED: "generation worker started",
        GenerationEventType.CHUNK_PROGRESS: "chunk generation progress",
        GenerationEventType.CHUNK_COMMITTED: "chunk/checkpoint progress",
        GenerationEventType.ENTITY_COMPLETED: "entity completion",
        GenerationEventType.GENERATION_ACTIVITY: "generation activity",
        GenerationEventType.GENERATION_COMPLETED: "terminal job status",
        GenerationEventType.GENERATION_FAILED: "generation failed",
        GenerationEventType.GENERATION_CANCELLED: "generation cancelled",
        GenerationEventType.GENERATION_PAUSED: "generation paused",
        GenerationEventType.SEMANTIC_CALL_PROGRESS: "semantic attempt progress",
    }
    return ", ".join(
        f"{event_type}[{purposes.get(event_type, 'other')}]:{count}"
        for event_type, count in sorted(counts.items())
    ) or "none"



class GenerationServiceTerminalEventsMixin:
    """Publish terminal generation events with optional diagnostics."""

    def _publish_terminal_event_impl(
        self,
        job: GenerationJobResponse,
    ) -> None:
        """Publish the existing terminal event for any completed job outcome."""

        diagnostics_enabled = self._event_broker.diagnostics_enabled

        if diagnostics_enabled:
            self._event_broker.begin_job_diagnostics(
                data_model_id=job.data_model_id,
                job_id=job.job_id,
            )

        try:
            self._event_broker.publish(
                data_model_id=job.data_model_id,
                job_id=job.job_id,
                event_type=GenerationEventType.GENERATION_COMPLETED,
                data={
                    "job_id": job.job_id,
                    "status": job.status.value,
                    "generated_rows": job.total_generated_rows,
                    "expected_rows": job.total_target_rows,
                    "elapsed_seconds": job.elapsed_seconds,
                    "throughput_rows_per_second": (
                        job.total_generated_rows / job.elapsed_seconds
                        if job.elapsed_seconds and job.elapsed_seconds > 0
                        else None
                    ),
                    "peak_memory_mb": job.peak_memory_mb,
                    "progress": job.progress,
                },
            )

            if diagnostics_enabled:
                diagnostics = self._event_broker.diagnostics_snapshot(
                    data_model_id=job.data_model_id,
                    job_id=job.job_id,
                )
                logger.info(
                    "[FORGE SSE][JOB] timestamp=%s job_id=%s status=%s "
                    "published={%s} scheduled={%s}",
                    datetime.now(timezone.utc).isoformat(),
                    job.job_id,
                    job.status.value,
                    _format_sse_event_counts(
                        diagnostics["published_by_type"]
                    ),
                    _format_sse_event_counts(
                        diagnostics["scheduled_by_type"]
                    ),
                )
        finally:
            if diagnostics_enabled:
                self._event_broker.end_job_diagnostics(
                    data_model_id=job.data_model_id,
                    job_id=job.job_id,
                )
