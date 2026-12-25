"""Executor Chunk Lifecycle

Author:
-------
Ranjoy Sen

Purpose:
--------
Manages mutable state and callbacks for entity generation chunks.

Responsibilities:
-----------------
- Handle chunk-start and field-activity notifications.
- Track chunk progress and completion.
- Publish chunk lifecycle information through generation callbacks.
- Maintain lifecycle state for the active entity execution."""

from __future__ import annotations

from time import perf_counter
from typing import Any

from app.constants.generation_events import GenerationEventType
from app.models.generation_log_model import (
    GenerationLogEntry,
    GenerationLogStage,
    GenerationLogStatus,
)
from app.services.generation.execution.run import GenerationChunkRun


def _incremental_rss_bytes(baseline_bytes: int, observed_bytes: int) -> int:
    return max(0, observed_bytes - baseline_bytes)

class ExecutorChunkLifecycle:
    """Own mutable state and callbacks for one entity's chunks."""

    def __init__(self, *, executor, before_semantic_call, context, data_model_id, entity, entity_name, entity_start_memory_bytes, job_id, target_rows, checkpoint, chunk_size, process, on_chunk_completed):
        self._executor = executor
        self._before_semantic_call = before_semantic_call
        self._context = context
        self._data_model_id = data_model_id
        self._entity = entity
        self._entity_name = entity_name
        self._entity_start_memory_bytes = entity_start_memory_bytes
        self._job_id = job_id
        self._target_rows = target_rows
        self._checkpoint = checkpoint
        self._chunk_size = chunk_size
        self._process = process
        self._on_chunk_completed = on_chunk_completed
        self.entity_peak_memory_bytes = 0
        self.chunk_runs = []
        self.chunk_started_at = {}
        self.chunk_progress_last_published_at = {}
        self.chunk_peak_memory_bytes = {}
        self.entity_semantic_calls = []
        self.chunk_semantic_calls = {}

    def handle_chunk_start(self, completed_entity_name: str, chunk_number: int, chunk_start: int, chunk_end: int) -> None:
        self.chunk_started_at[chunk_number] = perf_counter()
        current_rss_bytes = self._process.memory_info().rss
        self.chunk_peak_memory_bytes[chunk_number] = current_rss_bytes
        self.entity_peak_memory_bytes = max(self.entity_peak_memory_bytes, _incremental_rss_bytes(self._entity_start_memory_bytes, current_rss_bytes))
        self.chunk_semantic_calls[chunk_number] = []
        activity = self._executor._generation_log_store.append(data_model_id=self._data_model_id, job_id=self._job_id, entry=GenerationLogEntry(sequence=0, entity_name=self._entity_name, stage=GenerationLogStage.CHUNK_GENERATION, status=GenerationLogStatus.STARTED, chunk_number=chunk_number), persist=False)
        if self._executor._event_broker is not None:
            self._executor._event_broker.publish(data_model_id=self._data_model_id, job_id=self._job_id, event_type=GenerationEventType.GENERATION_ACTIVITY, data=activity.model_dump(mode='json', exclude_none=True))
        self._executor._unique_semantics.prepare(entity=self._entity, target_rows=self._target_rows, data_model_id=self._data_model_id, job_id=self._job_id, entity_name=self._entity_name, chunk_number=chunk_number, chunk_start=chunk_start, chunk_end=chunk_end, context=self._context, chunk_semantic_calls=self.chunk_semantic_calls, before_semantic_call=self._before_semantic_call)

    def handle_field_activity(self, completed_entity_name: str, chunk_number: int, field_name: str, status: GenerationLogStatus) -> None:
        activity = self._executor._generation_log_store.append(data_model_id=self._data_model_id, job_id=self._job_id, entry=GenerationLogEntry(sequence=0, entity_name=completed_entity_name, stage=GenerationLogStage.FIELD_GENERATION, status=status, field_name=field_name, chunk_number=chunk_number), persist=False)
        if self._executor._event_broker is not None:
            self._executor._event_broker.publish(data_model_id=self._data_model_id, job_id=self._job_id, event_type=GenerationEventType.GENERATION_ACTIVITY, data=activity.model_dump(mode='json', exclude_none=True))

    def handle_chunk_progress(self, progress_entity_name: str, chunk_number: int, chunk_generated_rows: int, chunk_target_rows: int) -> None:
        if self._executor._event_broker is None:
            return
        now = perf_counter()
        last_published_at = self.chunk_progress_last_published_at.get(chunk_number, 0.0)
        is_final = chunk_generated_rows >= chunk_target_rows
        if not is_final and now - last_published_at < 0.25:
            return
        self._executor._event_broker.publish(data_model_id=self._data_model_id, job_id=self._job_id, event_type=GenerationEventType.CHUNK_PROGRESS, data={'entity_name': progress_entity_name, 'chunk_number': chunk_number, 'chunk_generated_rows': chunk_generated_rows, 'chunk_target_rows': chunk_target_rows})
        self.chunk_progress_last_published_at[chunk_number] = now

    def handle_chunk_completed(self, completed_entity_name: str, chunk_number: int, total_chunks: int, generated_rows: int, chunk_rows: list[dict[str, Any]]) -> None:
        self._executor._artifact_writer.write_chunk(data_model_id=self._data_model_id, job_id=self._job_id, entity_name=completed_entity_name, chunk_number=chunk_number, rows=chunk_rows, attempt_id=self._checkpoint.attempt_id, row_start=(chunk_number - 1) * self._chunk_size)
        current_rss_bytes = self._process.memory_info().rss
        self.chunk_peak_memory_bytes[chunk_number] = max(self.chunk_peak_memory_bytes.get(chunk_number, current_rss_bytes), current_rss_bytes)
        self.entity_peak_memory_bytes = max(self.entity_peak_memory_bytes, _incremental_rss_bytes(self._entity_start_memory_bytes, current_rss_bytes))
        chunk_elapsed_seconds = perf_counter() - self.chunk_started_at.get(chunk_number, perf_counter())
        self.chunk_runs.append(GenerationChunkRun(chunk_number=chunk_number, target_rows=len(chunk_rows), generated_rows=len(chunk_rows), elapsed_seconds=chunk_elapsed_seconds, peak_memory_mb=self.chunk_peak_memory_bytes[chunk_number] / (1024 * 1024), unique_semantic_calls=tuple(self.chunk_semantic_calls.get(chunk_number, []))))
        if self._on_chunk_completed is not None:
            self._on_chunk_completed(completed_entity_name, chunk_number, total_chunks, generated_rows, chunk_rows, chunk_elapsed_seconds, self.chunk_peak_memory_bytes[chunk_number] / (1024 * 1024), list(self.chunk_semantic_calls.get(chunk_number, [])), list(self.entity_semantic_calls))
