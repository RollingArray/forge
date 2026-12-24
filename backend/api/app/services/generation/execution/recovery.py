"""
File: generation_execution_recovery.py
Generation Execution Recovery

Author:
-------
Ranjoy Sen

Purpose:
--------
Handles generation execution failures and determines the durable recovery outcome.

Responsibilities:
-----------------
- Inspect checkpoint evidence to identify recoverable completed work.
- Persist partial completion or failure state and associated logs.
- Publish the appropriate terminal generation event.
"""
import traceback
from datetime import datetime, timezone
from math import ceil

from app.models.generation_finalization_status_model import (
    GenerationFinalizationStatus,
)

from app.models.generation_log_model import (
    GenerationLogEntry,
    GenerationLogStage,
    GenerationLogStatus,
)
from app.models.generation_model import (
    GenerationEntityStatus,
    GenerationJobStatus,
)


def handle_generation_execution_failure(
    job,
    exc,
    *,
    checkpoint_store,
    job_store,
    generation_log_store,
    publish_terminal_event,
) -> None:
    import traceback

    print(
        f"[GENERATION FAILURE] job_id={job.job_id} "
        f"data_model_id={job.data_model_id} "
        f"error_type={type(exc).__name__} error={exc}",
        flush=True,
    )
    traceback.print_exception(
        type(exc),
        exc,
        exc.__traceback__,
    )

    cause = exc.__cause__
    depth = 0
    while cause is not None and depth < 5:
        print(
            f"[GENERATION FAILURE CAUSE {depth + 1}] "
            f"type={type(cause).__name__} error={cause}",
            flush=True,
        )
        cause = cause.__cause__
        depth += 1

    manifest = checkpoint_store.get(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
    )

    usable_rows = 0
    recovered_rows: dict[str, int] = {}
    committed_rows_total = 0
    recovery_errors: list[str] = []

    if manifest is not None:
        for entity in job.entities:
            entity_checkpoint = manifest.entities.get(
                entity.entity_name
            )

            if entity_checkpoint is None:
                recovery_errors.append(
                    f"Missing manifest entity '{entity.entity_name}'."
                )
                entity.generated_rows = 0
                entity.completed_chunks = 0
                entity.status = GenerationEntityStatus.FAILED
                continue

            committed_rows_total += (
                entity_checkpoint.committed_rows
            )

            entity.generated_rows = (
                entity_checkpoint.committed_rows
            )
            entity.completed_chunks = len(
                entity_checkpoint.chunks
            )
            entity.total_chunks = (
                ceil(
                    entity_checkpoint.target_rows
                    / manifest.chunk_size
                )
                if entity_checkpoint.target_rows > 0
                else 0
            )

            artifacts_valid = True

            for chunk in entity_checkpoint.chunks:
                try:
                    checkpoint_store.verify_artifact(
                        data_model_id=job.data_model_id,
                        job_id=job.job_id,
                        artifact=chunk.artifact,
                    )
                except Exception as recovery_exc:
                    artifacts_valid = False
                    recovery_errors.append(
                        f"Chunk {chunk.chunk_number} of "
                        f"'{entity.entity_name}' failed integrity "
                        f"verification: {recovery_exc}"
                    )

            finalization = entity_checkpoint.finalization
            finalized = (
                finalization.status == GenerationFinalizationStatus.COMMITTED
                and finalization.output is not None
            )

            if finalized and artifacts_valid:
                try:
                    checkpoint_store.verify_artifact(
                        data_model_id=job.data_model_id,
                        job_id=job.job_id,
                        artifact=finalization.output,
                    )
                except Exception as recovery_exc:
                    finalized = False
                    recovery_errors.append(
                        f"Final output of '{entity.entity_name}' "
                        f"failed integrity verification: {recovery_exc}"
                    )

            if (
                finalized
                and artifacts_valid
                and entity_checkpoint.committed_rows
                == entity_checkpoint.target_rows
            ):
                entity.status = GenerationEntityStatus.COMPLETED
                recovered_rows[entity.entity_name] = (
                    entity_checkpoint.target_rows
                )
                usable_rows += entity_checkpoint.target_rows
            else:
                entity.status = GenerationEntityStatus.FAILED

    else:
        recovery_errors.append(
            "Checkpoint manifest is missing during exception recovery."
        )
        for entity in job.entities:
            entity.generated_rows = 0
            entity.completed_chunks = 0
            entity.status = GenerationEntityStatus.FAILED

    job.total_generated_rows = committed_rows_total
    job.progress = (
        min(
            committed_rows_total / job.total_target_rows,
            1.0,
        )
        if job.total_target_rows > 0
        else 1.0
    )

    all_entities_finalized = (
        manifest is not None
        and len(manifest.entities) == len(job.entities)
        and all(
            entity.status == GenerationEntityStatus.COMPLETED
            for entity in job.entities
        )
    )

    if all_entities_finalized:
        job.status = GenerationJobStatus.COMPLETED
    elif usable_rows > 0:
        job.status = GenerationJobStatus.PARTIALLY_COMPLETED
    else:
        job.status = GenerationJobStatus.FAILED

    job.error = str(exc)
    if recovery_errors:
        job.error += " | Recovery verification: " + "; ".join(
            recovery_errors
        )

    job.completed_at = datetime.now(timezone.utc)
    job_store.save(job)

    is_partial = (
        job.status == GenerationJobStatus.PARTIALLY_COMPLETED
    )
    is_completed = (
        job.status == GenerationJobStatus.COMPLETED
    )
    generation_log_store.append(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        entry=GenerationLogEntry(
            sequence=0,
            stage=(
                GenerationLogStage.CHUNK_COMMITTED
                if is_partial
                else GenerationLogStage.COMPLETED
                if is_completed
                else GenerationLogStage.FAILED
            ),
            status=(
                GenerationLogStatus.COMPLETED
                if is_partial or is_completed
                else GenerationLogStatus.FAILED
            ),
            generated_rows=usable_rows,
            error_type=type(exc).__name__,
            error_message=(
                f"Generation stopped with usable output: {exc}"
                if is_partial
                else str(exc)
            ),
            traceback=traceback.format_exc(),
        )
    )
    publish_terminal_event(job)
