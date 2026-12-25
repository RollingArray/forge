"""Executor UNIQUE Semantic Generation

Author:
-------
Ranjoy Sen

Purpose:
--------
Generates and persists missing UNIQUE semantic assignments for entity fields.

Responsibilities:
-----------------
- Generate missing UNIQUE semantic values through the AI service.
- Coordinate semantic persistence and generation event reporting.
- Track semantic call progress during generation.
- Raise executor errors when UNIQUE semantic generation fails."""
from __future__ import annotations

from time import perf_counter

from app.constants.generation_events import GenerationEventType
from app.constants.specification_vocabulary import SEMANTIC_MODE_UNIQUE
from app.models.generation_log_model import (
    GenerationLogEntry,
    GenerationLogStage,
    GenerationLogStatus,
)
from app.services.ai.service import AIService
from app.services.generation.events.event_broker import GenerationEventBroker
from app.services.generation.execution.executor_errors import GenerationExecutionError
from app.services.generation.execution.executor_unique_progress import (
    ExecutorUniqueSemanticProgress,
)
from app.services.generation.persistence.log_store import GenerationLogStore
from app.services.generation.persistence.semantic_store import GenerationSemanticStore


class ExecutorUniqueSemanticGeneration:
    """Generate and persist missing UNIQUE semantic assignments."""

    def __init__(self, *, ai_service: AIService | None, semantic_store: GenerationSemanticStore, event_broker: GenerationEventBroker | None, generation_log_store: GenerationLogStore) -> None:
        self._ai_service = ai_service
        self._semantic_store = semantic_store
        self._event_broker = event_broker
        self._generation_log_store = generation_log_store

    def generate(self, *, missing_row_indices: list[int], values_by_row: dict[int, str], description: str, data_model_id: str, job_id: str, entity_name: str, field_name: str, chunk_number: int, chunk_semantic_calls: dict[int, list[dict[str, object]]], before_semantic_call) -> dict[int, str]:
        """Generate and persist values for unassigned row positions."""
        if missing_row_indices:
            if self._ai_service is None:
                raise GenerationExecutionError(f'Semantic generation requires an AI service for {entity_name}.{field_name}.')
            missing_count = len(missing_row_indices)
            semantic_call_number = 0
            semantic_progress = ExecutorUniqueSemanticProgress(event_broker=self._event_broker, chunk_semantic_calls=chunk_semantic_calls, entity_name=entity_name, field_name=field_name, chunk_number=chunk_number, data_model_id=data_model_id, job_id=job_id)
            semantic_activity = self._generation_log_store.append(data_model_id=data_model_id, job_id=job_id, entry=GenerationLogEntry(sequence=0, entity_name=entity_name, stage=GenerationLogStage.SEMANTIC_GENERATION, status=GenerationLogStatus.STARTED, field_name=field_name, chunk_number=chunk_number, requested_count=missing_count))
            if self._event_broker is not None:
                self._event_broker.publish(data_model_id=data_model_id, job_id=job_id, event_type=GenerationEventType.GENERATION_ACTIVITY, data=semantic_activity.model_dump(mode='json', exclude_none=True))
            semantic_started_at = perf_counter()
            semantic_call_kwargs = {'description': description, 'mode': SEMANTIC_MODE_UNIQUE, 'count': missing_count, 'exclude_values': list(values_by_row.values()), 'on_call_completed': semantic_progress.record_semantic_call, 'on_progress': semantic_progress.publish_semantic_progress}
            if before_semantic_call is not None:
                semantic_call_kwargs['before_semantic_call'] = before_semantic_call
            semantic_batch = self._ai_service.generate_semantic_values(**semantic_call_kwargs)
            semantic_elapsed_seconds = perf_counter() - semantic_started_at
            if not isinstance(semantic_batch, list) or len(semantic_batch) != missing_count or any((not isinstance(value, str) or not value.strip() for value in semantic_batch)):
                raise GenerationExecutionError(f'Semantic generation for {entity_name}.{field_name} returned an invalid batch; expected {missing_count} non-empty string values.')
            normalized_existing = {value.strip().casefold() for value in values_by_row.values()}
            normalized_batch = [value.strip().casefold() for value in semantic_batch]
            if len(set(normalized_batch)) != missing_count or normalized_existing.intersection(normalized_batch):
                raise GenerationExecutionError(f'Semantic generation for {entity_name}.{field_name} returned duplicate or previously assigned UNIQUE values.')
            new_assignments = dict(zip(missing_row_indices, semantic_batch, strict=True))
            self._semantic_store.commit_unique_values(data_model_id=data_model_id, job_id=job_id, entity_name=entity_name, field_name=field_name, values_by_row=new_assignments)
            values_by_row.update(new_assignments)
            semantic_activity = self._generation_log_store.append(data_model_id=data_model_id, job_id=job_id, entry=GenerationLogEntry(sequence=0, entity_name=entity_name, stage=GenerationLogStage.SEMANTIC_GENERATION, status=GenerationLogStatus.COMPLETED, field_name=field_name, chunk_number=chunk_number, requested_count=missing_count, elapsed_seconds=semantic_elapsed_seconds))
            if self._event_broker is not None:
                self._event_broker.publish(data_model_id=data_model_id, job_id=job_id, event_type=GenerationEventType.GENERATION_ACTIVITY, data=semantic_activity.model_dump(mode='json', exclude_none=True))
        return values_by_row
