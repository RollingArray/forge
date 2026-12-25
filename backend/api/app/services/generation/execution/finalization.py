"""
File: generation_execution_finalization.py
Generation Execution Finalization

Author:
-------
Ranjoy Sen

Purpose:
--------
Handles entity completion after its generated artifacts have been committed.

Responsibilities:
-----------------
- Verify committed entity finalization evidence.
- Update and persist entity completion progress.
- Publish entity-completed events with execution diagnostics.
"""
from datetime import datetime, timezone
from math import ceil

from app.constants.generation_events import GenerationEventType
from app.models.generation_finalization_status_model import (
    GenerationFinalizationStatus,
)

from app.models.generation_model import GenerationEntityStatus


def handle_generation_entity_completed(
    entity_run,
    *,
    job,
    checkpoint_store,
    job_store,
    event_broker,
    format_sse_event_counts,
    logger,
) -> None:
    manifest = checkpoint_store.get(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
    )

    if manifest is None:
        raise RuntimeError(
            "Checkpoint manifest disappeared during entity completion."
        )

    entity_checkpoint = manifest.entities.get(
        entity_run.entity_name
    )

    if entity_checkpoint is None:
        raise RuntimeError(
            f"Checkpoint entity '{entity_run.entity_name}' is missing."
        )

    finalization = entity_checkpoint.finalization

    if (
        entity_checkpoint.committed_rows
        != entity_checkpoint.target_rows
        or finalization.status != GenerationFinalizationStatus.COMMITTED
        or finalization.output is None
    ):
        raise RuntimeError(
            f"Entity '{entity_run.entity_name}' cannot be marked "
            "complete without committed finalization evidence."
        )

    checkpoint_store.verify_artifact(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        artifact=finalization.output,
    )

    entity_progress = next(
        (
            item
            for item in job.entities
            if item.entity_name == entity_run.entity_name
        ),
        None,
    )

    if entity_progress is None:
        raise RuntimeError(
            f"Job projection has no entity "
            f"'{entity_run.entity_name}'."
        )

    entity_progress.generated_rows = (
        entity_checkpoint.committed_rows
    )
    entity_progress.completed_chunks = len(
        entity_checkpoint.chunks
    )
    entity_progress.total_chunks = (
        ceil(entity_checkpoint.target_rows / manifest.chunk_size)
        if entity_checkpoint.target_rows > 0
        else 0
    )
    entity_progress.status = GenerationEntityStatus.COMPLETED
    entity_progress.elapsed_seconds = entity_run.elapsed_seconds
    entity_progress.peak_memory_mb = entity_run.peak_memory_mb
    entity_progress.throughput_rows_per_second = (
        entity_run.generated_rows / entity_run.elapsed_seconds
        if entity_run.elapsed_seconds
        and entity_run.elapsed_seconds > 0
        else None
    )
    entity_progress.vocabulary_semantic_calls = list(
        entity_run.vocabulary_semantic_calls
    )

    job.total_generated_rows = sum(
        item.committed_rows
        for item in manifest.entities.values()
    )
    job.progress = (
        job.total_generated_rows / job.total_target_rows
        if job.total_target_rows > 0
        else 1.0
    )

    job_store.save(job)

    event_broker.publish(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        event_type=GenerationEventType.ENTITY_COMPLETED,
        data={
            "entity_name": entity_run.entity_name,
            "target_rows": entity_checkpoint.target_rows,
            "generated_rows": entity_checkpoint.committed_rows,
            "status": GenerationEntityStatus.COMPLETED.value,
            "elapsed_seconds": entity_progress.elapsed_seconds,
            "throughput_rows_per_second": (
                entity_progress.throughput_rows_per_second
            ),
            "peak_memory_mb": entity_progress.peak_memory_mb,
            "progress": job.progress,
        },
    )

    if event_broker.diagnostics_enabled:
        diagnostics = event_broker.diagnostics_snapshot(
            data_model_id=job.data_model_id,
            job_id=job.job_id,
        )
        published = diagnostics["published_by_entity"].get(
            entity_run.entity_name, {}
        )
        scheduled = diagnostics["scheduled_by_entity"].get(
            entity_run.entity_name, {}
        )
        logger.info(
            "[FORGE SSE][ENTITY] timestamp=%s job_id=%s "
            "entity=%s published={%s} scheduled={%s}",
            datetime.now(timezone.utc).isoformat(),
            job.job_id,
            entity_run.entity_name,
            format_sse_event_counts(published),
            format_sse_event_counts(scheduled),
        )
