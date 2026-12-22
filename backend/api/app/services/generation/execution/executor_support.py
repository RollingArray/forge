"""Generation Executor Support

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides shared checkpoint, recovery and execution support for the generation executor.

Responsibilities:
-----------------
- Inspect existing checkpoints and determine the entity resume position.
- Identify missing chunks and committed or durable generated rows.
- Determine whether an entity has been fully committed.
- Restore entity identity key spaces from committed generation artifacts.
- Coordinate supporting generation services and stores."""

from __future__ import annotations
from time import perf_counter
from typing import Any, Callable
import psutil
from app.models.generation_model import GenerationSemanticCallProgress
from app.models.generation_log_model import GenerationLogEntry
from app.services.generation.engine.context import GenerationContext
from app.services.generation.execution.run import GenerationChunkRun, GenerationEntityRun, GenerationRun
from app.services.generation.engine.entity_generator import EntityGenerator
from app.services.generation.artifacts.writer import GenerationArtifactWriter
from app.services.generation.planning.planner import GenerationPlan
from app.constants.generation import SEMANTIC_VOCABULARY_SIZE
from app.services.ai_service import AIService
from app.services.generation.persistence.semantic_store import GenerationSemanticStore
from app.services.generation.persistence.checkpoint_store import GenerationCheckpointStore
from app.services.generation.events.event_broker import GenerationEventBroker
from app.services.generation.persistence.log_store import GenerationLogStore
from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.engine.value_conversion import convert_value
from app.services.generation.execution.executor_errors import GenerationExecutionError
from app.services.generation.execution.executor_semantic_preparation import ExecutorSemanticPreparation
from app.services.generation.execution.executor_unique_semantics import ExecutorUniqueSemanticCoordinator
from app.services.generation.execution.executor_chunk_lifecycle import ExecutorChunkLifecycle


class GenerationExecutorSupport:
    def __init__(self, *, seed: int, ai_service: AIService | None=None, semantic_store: GenerationSemanticStore | None=None, checkpoint_store: GenerationCheckpointStore | None=None, event_broker: GenerationEventBroker | None=None, generation_log_store: GenerationLogStore | None=None, artifact_reader: GenerationArtifactReader | None=None, artifact_writer: GenerationArtifactWriter | None=None) -> None:
            self._seed = seed
            self._ai_service = ai_service
            self._semantic_store = semantic_store if semantic_store is not None else GenerationSemanticStore()
            self._checkpoint_store = checkpoint_store if checkpoint_store is not None else GenerationCheckpointStore()
            self._event_broker = event_broker
            self._generation_log_store = generation_log_store if generation_log_store is not None else GenerationLogStore()
            self._artifact_reader = artifact_reader if artifact_reader is not None else GenerationArtifactReader(checkpoint_store=self._checkpoint_store)
            self._artifact_writer = artifact_writer if artifact_writer is not None else GenerationArtifactWriter(checkpoint_store=self._checkpoint_store)
            self._semantic_preparation = ExecutorSemanticPreparation(ai_service=self._ai_service, semantic_store=self._semantic_store, event_broker=self._event_broker, generation_log_store=self._generation_log_store)
            self._unique_semantics = ExecutorUniqueSemanticCoordinator(ai_service=self._ai_service, semantic_store=self._semantic_store, artifact_reader=self._artifact_reader, event_broker=self._event_broker, generation_log_store=self._generation_log_store)

    def has_existing_checkpoint(self, data_model_id: str, job_id: str) -> bool:
            """Return whether durable execution state already exists."""
            return self._checkpoint_store.get(data_model_id=data_model_id, job_id=job_id) is not None

    def _get_start_chunk(self, *, data_model_id: str, job_id: str, entity_name: str) -> int:
            """Return the first chunk after the contiguous committed prefix.

            Retained for compatibility with callers that require a contiguous
            starting point. Sparse recovery must use _get_missing_chunks().
            """
            checkpoint = self._checkpoint_store.get(data_model_id=data_model_id, job_id=job_id)
            if checkpoint is None:
                return 1
            entity_state = checkpoint.entities.get(entity_name)
            if entity_state is None:
                return 1
            committed = {chunk.chunk_number for chunk in entity_state.chunks}
            next_chunk = 1
            while next_chunk in committed:
                next_chunk += 1
            return next_chunk

    def _get_missing_chunks(self, *, data_model_id: str, job_id: str, entity_name: str, total_chunks: int) -> list[int]:
            """Return every uncommitted chunk in original generation order."""
            checkpoint = self._checkpoint_store.get(data_model_id=data_model_id, job_id=job_id)
            if checkpoint is None:
                raise GenerationExecutionError(f'Generation checkpoint is missing for job: {job_id}')
            entity_state = checkpoint.entities.get(entity_name)
            if entity_state is None:
                raise GenerationExecutionError(f'Entity {entity_name!r} is missing from the checkpoint.')
            committed = {chunk.chunk_number for chunk in entity_state.chunks}
            return [chunk_number for chunk_number in range(1, total_chunks + 1) if chunk_number not in committed]

    def _get_committed_rows(self, *, data_model_id: str, job_id: str, entity_name: str) -> int:
            """Return the authoritative committed row count from the v2 manifest."""
            return self._checkpoint_store.get_committed_rows(data_model_id=data_model_id, job_id=job_id, entity_name=entity_name)

    def _get_durable_generated_rows(self, *, data_model_id: str, job_id: str, entity_name: str) -> int:
            return self._get_committed_rows(data_model_id=data_model_id, job_id=job_id, entity_name=entity_name)

    def _is_entity_fully_committed(self, *, data_model_id: str, job_id: str, entity_name: str, total_chunks: int) -> bool:
            """Completion requires committed chunks and committed final output."""
            from app.models.generation_persistence import GenerationFinalizationStatus
            checkpoint = self._checkpoint_store.get(data_model_id=data_model_id, job_id=job_id)
            if checkpoint is None:
                return False
            entity_state = checkpoint.entities.get(entity_name)
            if entity_state is None:
                return False
            return entity_state.committed_rows == entity_state.target_rows and entity_state.finalization.status == GenerationFinalizationStatus.COMMITTED and (entity_state.finalization.output is not None)

    def _restore_entity_key_space(self, *, data_model_id: str, job_id: str, entity_name: str, identity_fields: tuple[str, ...], field_types: dict[str, Any], context: GenerationContext) -> None:
            """Restore committed identity keys without losing global row positions."""
            if not identity_fields:
                return
            indexed_key_space = self._artifact_reader.get_identity_keys_by_row(data_model_id=data_model_id, job_id=job_id, entity_name=entity_name, identity_fields=identity_fields)
            if not indexed_key_space:
                return
            typed_key_space = {row_index: tuple((convert_value(value, field_types.get(field_name)) for field_name, value in zip(identity_fields, key, strict=True))) for row_index, key in indexed_key_space.items()}
            context.restore_key_space(entity_name=entity_name, identity_fields=identity_fields, key_space=typed_key_space)
