"""Executor Vocabulary Semantic Generation

Author:
-------
Ranjoy Sen

Purpose:
--------
Owns the lifecycle of fresh entity-level VOCABULARY semantic generation.

Responsibilities:
-----------------
- Generate semantic values through the configured AI service.
- Persist generated values in the semantic store.
- Coordinate generation events and log entries.
- Report semantic-generation failures through executor exceptions."""

from __future__ import annotations

from time import perf_counter

from app.constants.generation_events import GenerationEventType
from app.models.generation_log_model import (
    GenerationLogEntry,
    GenerationLogStage,
    GenerationLogStatus,
)
from app.services.ai.service import AIService
from app.services.generation.events.event_broker import GenerationEventBroker
from app.services.generation.execution.executor_errors import GenerationExecutionError
from app.services.generation.persistence.log_store import GenerationLogStore
from app.services.generation.persistence.semantic_store import GenerationSemanticStore


class ExecutorSemanticGeneration:
    """Own the lifecycle of fresh VOCABULARY semantic generation."""

    def __init__(
        self,
        *,
        ai_service: AIService | None,
        semantic_store: GenerationSemanticStore,
        event_broker: GenerationEventBroker | None,
        generation_log_store: GenerationLogStore,
    ) -> None:
        self._ai_service = ai_service
        self._semantic_store = semantic_store
        self._event_broker = event_broker
        self._generation_log_store = generation_log_store

    def generate(
        self,
        *,
        field: dict,
        description: str,
        normalized_mode: str,
        effective_vocabulary_size: int,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        entity_semantic_calls: list[dict[str, object]],
    ) -> list[str]:
        """Generate, validate, persist, and report one vocabulary."""
        if self._ai_service is None:
            raise GenerationExecutionError(f"Semantic generation requires an AI service for {entity_name}.{field['name']}.")

        def record_entity_semantic_call(requested_count: int, returned_count: int, elapsed_seconds: float, refill: bool) -> None:
            entity_semantic_calls.append({'field': field['name'], 'call_number': len(entity_semantic_calls) + 1, 'requested_count': requested_count, 'returned_count': returned_count, 'elapsed_seconds': elapsed_seconds, 'refill': refill})

        def publish_entity_semantic_progress(progress: dict[str, object]) -> None:
            if self._event_broker is None:
                return
            attempt_number = int(progress['attempt_number'])
            self._event_broker.publish(data_model_id=data_model_id, job_id=job_id, event_type=GenerationEventType.SEMANTIC_CALL_PROGRESS, data={'entity_name': entity_name, 'field_name': field['name'], 'status': progress['status'], 'attempt_number': attempt_number, 'call_number': attempt_number, 'max_attempts': progress['max_attempts'], 'requested_count': progress['requested_count'], 'returned_count': progress.get('returned_count'), 'new_unique_count': progress.get('new_unique_count'), 'duplicate_count': progress.get('duplicate_count'), 'total_count': progress['total_count'], 'total_unique_count': progress['total_unique_count'], 'elapsed_seconds': progress.get('elapsed_seconds'), 'refill': progress['refill']})

        semantic_started_activity = self._generation_log_store.append(data_model_id=data_model_id, job_id=job_id, entry=GenerationLogEntry(sequence=0, entity_name=entity_name, stage=GenerationLogStage.SEMANTIC_GENERATION, status=GenerationLogStatus.STARTED, field_name=field['name'], requested_count=effective_vocabulary_size))

        if self._event_broker is not None:
            self._event_broker.publish(data_model_id=data_model_id, job_id=job_id, event_type=GenerationEventType.GENERATION_ACTIVITY, data=semantic_started_activity.model_dump(mode='json', exclude_none=True))

        semantic_started_at = perf_counter()

        try:
            semantic_values = self._ai_service.generate_semantic_values(description=description, mode=normalized_mode, count=effective_vocabulary_size, on_call_completed=record_entity_semantic_call, on_progress=publish_entity_semantic_progress)
            if len(semantic_values) != effective_vocabulary_size:
                raise GenerationExecutionError(f"Semantic generation for {entity_name}.{field['name']} returned {len(semantic_values)} values; expected {effective_vocabulary_size}.")
            self._semantic_store.save_vocabulary(data_model_id=data_model_id, job_id=job_id, entity_name=entity_name, field_name=field['name'], values=semantic_values)
        except Exception as exc:
            semantic_elapsed_seconds = perf_counter() - semantic_started_at
            semantic_failed_activity = self._generation_log_store.append(data_model_id=data_model_id, job_id=job_id, entry=GenerationLogEntry(sequence=0, entity_name=entity_name, stage=GenerationLogStage.SEMANTIC_GENERATION, status=GenerationLogStatus.FAILED, field_name=field['name'], requested_count=effective_vocabulary_size, elapsed_seconds=semantic_elapsed_seconds, error_type=type(exc).__name__, error_message=str(exc)))
            if self._event_broker is not None:
                self._event_broker.publish(data_model_id=data_model_id, job_id=job_id, event_type=GenerationEventType.GENERATION_ACTIVITY, data=semantic_failed_activity.model_dump(mode='json', exclude_none=True))
            raise

        semantic_elapsed_seconds = perf_counter() - semantic_started_at

        semantic_completed_activity = self._generation_log_store.append(data_model_id=data_model_id, job_id=job_id, entry=GenerationLogEntry(sequence=0, entity_name=entity_name, stage=GenerationLogStage.SEMANTIC_GENERATION, status=GenerationLogStatus.COMPLETED, field_name=field['name'], requested_count=effective_vocabulary_size, elapsed_seconds=semantic_elapsed_seconds))

        if self._event_broker is not None:
            self._event_broker.publish(data_model_id=data_model_id, job_id=job_id, event_type=GenerationEventType.GENERATION_ACTIVITY, data=semantic_completed_activity.model_dump(mode='json', exclude_none=True))
        return semantic_values
