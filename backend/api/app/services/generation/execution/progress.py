"""
File: generation_execution_progress.py
Generation Execution Progress

Author:
-------
Ranjoy Sen

Purpose:
--------
Processes completed generation chunks and updates durable execution progress.

Responsibilities:
-----------------
- Verify committed chunk checkpoint evidence.
- Update and persist job and entity progress projections.
- Publish chunk progress events and consume pending control requests.
"""
from math import ceil

from app.constants.generation_events import GenerationEventType
from app.models.generation_model import (
    GenerationChunkProgress,
    GenerationEntityStatus,
    GenerationSemanticCallProgress,
)


def handle_generation_chunk_completed(
    entity_name: str,
    chunk_number: int,
    total_chunks: int,
    generated_rows: int,
    _chunk_rows: list[dict[str, object]],
    chunk_elapsed_seconds: float | None = None,
    chunk_peak_memory_mb: float | None = None,
    unique_semantic_calls: list[dict[str, object]] | None = None,
    vocabulary_semantic_calls: list[dict[str, object]] | None = None,
    *,
    job,
    checkpoint_store,
    job_store,
    event_broker,
    wait_for_e2e_gate,
    consume_control,
) -> object:
    manifest = checkpoint_store.get(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
    )

    if manifest is None:
        raise RuntimeError(
            "Checkpoint manifest disappeared after chunk commit."
        )

    entity_checkpoint = manifest.entities.get(entity_name)
    if entity_checkpoint is None:
        raise RuntimeError(
            f"Committed checkpoint entity '{entity_name}' is missing."
        )

    committed_chunk = next(
        (
            item
            for item in entity_checkpoint.chunks
            if item.chunk_number == chunk_number
        ),
        None,
    )

    if committed_chunk is None:
        raise RuntimeError(
            f"Chunk {chunk_number} of '{entity_name}' "
            "was reported complete without manifest evidence."
        )

    if (
        committed_chunk.row_count != len(_chunk_rows)
        or committed_chunk.row_start
        != (chunk_number - 1) * manifest.chunk_size
    ):
        raise RuntimeError(
            f"Chunk {chunk_number} of '{entity_name}' "
            "does not match its committed manifest evidence."
        )

    entity_progress = next(
        (
            item
            for item in job.entities
            if item.entity_name == entity_name
        ),
        None,
    )

    if entity_progress is None:
        raise RuntimeError(
            f"Job projection has no entity '{entity_name}'."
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
    entity_progress.status = GenerationEntityStatus.RUNNING
    entity_progress.vocabulary_semantic_calls = [
        GenerationSemanticCallProgress.model_validate(call)
        for call in (vocabulary_semantic_calls or [])
    ]

    entity_progress.chunks = [
        chunk
        for chunk in entity_progress.chunks
        if chunk.chunk_number != chunk_number
    ]

    entity_progress.chunks.append(
        GenerationChunkProgress(
            chunk_number=chunk_number,
            target_rows=committed_chunk.row_count,
            generated_rows=committed_chunk.row_count,
            status=GenerationEntityStatus.COMPLETED,
            elapsed_seconds=chunk_elapsed_seconds,
            peak_memory_mb=chunk_peak_memory_mb,
            throughput_rows_per_second=(
                committed_chunk.row_count / chunk_elapsed_seconds
                if chunk_elapsed_seconds
                and chunk_elapsed_seconds > 0
                else None
            ),
            unique_semantic_calls=[
                GenerationSemanticCallProgress.model_validate(call)
                for call in (unique_semantic_calls or [])
            ],
        )
    )

    entity_progress.chunks.sort(
        key=lambda chunk: chunk.chunk_number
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

    wait_for_e2e_gate(
        job.data_model_id,
        job.job_id,
        chunk_number,
    )

    event_broker.publish(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        event_type=GenerationEventType.CHUNK_COMMITTED,
        data={
            "entity_name": entity_name,
            "chunk_number": chunk_number,
            "total_chunks": total_chunks,
            "generated_rows": job.total_generated_rows,
            "entity_generated_rows": entity_progress.generated_rows,
            "entity_target_rows": entity_progress.target_rows,
            "checkpoint_updated_at": manifest.updated_at.isoformat(),
            "entity_progress": (
                entity_progress.generated_rows
                / entity_progress.target_rows
                if entity_progress.target_rows > 0
                else 0
            ),
            "progress": job.progress,
        },
    )

    consumed_status = consume_control()

    return consumed_status
