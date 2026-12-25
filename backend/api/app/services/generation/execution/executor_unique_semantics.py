"""Executor UNIQUE Semantic Coordination

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates recovery, generation and persistence of UNIQUE semantic assignments.

Responsibilities:
-----------------
- Manage UNIQUE semantic preparation for a generation chunk.
- Coordinate artifact recovery and semantic-value lookup.
- Delegate missing-value generation to the UNIQUE generation component.
- Use the semantic store, log store and event broker for lifecycle coordination."""

from __future__ import annotations

from typing import Callable

from app.constants.specification_vocabulary import (
    SEMANTIC_MODE_UNIQUE,
    STRING_GENERATOR_SEMANTIC,
)

from app.services.generation.engine.context import GenerationContext
from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.events.event_broker import GenerationEventBroker
from app.services.generation.persistence.log_store import GenerationLogStore
from app.services.generation.persistence.semantic_store import GenerationSemanticStore
from app.services.ai.service import AIService
from app.services.generation.execution.executor_errors import GenerationExecutionError
from app.services.generation.execution.executor_unique_generation import ExecutorUniqueSemanticGeneration
from app.services.generation.execution.executor_unique_recovery import ExecutorUniqueSemanticRecovery


class ExecutorUniqueSemanticCoordinator:
    """Manage UNIQUE semantic assignments for a generation chunk."""

    def __init__(
        self,
        *,
        ai_service: AIService | None,
        semantic_store: GenerationSemanticStore,
        artifact_reader: GenerationArtifactReader,
        event_broker: GenerationEventBroker | None,
        generation_log_store: GenerationLogStore,
    ) -> None:
        self._ai_service = ai_service
        self._semantic_store = semantic_store
        self._artifact_reader = artifact_reader
        self._event_broker = event_broker
        self._generation_log_store = generation_log_store

        self._generation = ExecutorUniqueSemanticGeneration(
            ai_service=self._ai_service,
            semantic_store=self._semantic_store,
            event_broker=self._event_broker,
            generation_log_store=self._generation_log_store,
        )
        self._recovery = ExecutorUniqueSemanticRecovery(
            semantic_store=self._semantic_store,
            artifact_reader=self._artifact_reader,
        )

    def prepare(
        self,
        *,
        entity: dict,
        target_rows: int,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        chunk_number: int,
        chunk_start: int,
        chunk_end: int,
        context: GenerationContext,
        chunk_semantic_calls: dict[int, list[dict[str, object]]],
        before_semantic_call: Callable[[], None] | None,
    ) -> None:
        """Recover and prepare UNIQUE semantic values for one chunk."""

        for field in entity.get("fields", []):
            generation = field.get("generation") or {}

            if generation.get("generator") != STRING_GENERATOR_SEMANTIC:
                continue

            parameters = generation.get("parameters") or {}
            mode = str(parameters.get("mode", "")).strip().upper()

            if mode != SEMANTIC_MODE_UNIQUE:
                continue

            field_name = field["name"]
            description = parameters.get("description")

            if not isinstance(description, str) or not description.strip():
                raise GenerationExecutionError(
                    f"Semantic field {entity_name}.{field_name} "
                    "is missing a valid description."
                )

            values_by_row = self._recovery.recover(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
                field_name=field_name,
                target_rows=target_rows,
            )

            missing_row_indices = [
                row_index
                for row_index in range(chunk_start, chunk_end)
                if row_index not in values_by_row
            ]

            if missing_row_indices:
                values_by_row = self._generation.generate(
                    missing_row_indices=missing_row_indices,
                    values_by_row=values_by_row,
                    description=description,
                    data_model_id=data_model_id,
                    job_id=job_id,
                    entity_name=entity_name,
                    field_name=field_name,
                    chunk_number=chunk_number,
                    chunk_semantic_calls=chunk_semantic_calls,
                    before_semantic_call=before_semantic_call,
                )

            context.add_unique_semantic_values(
                entity_name=entity_name,
                field_name=field_name,
                values_by_row=values_by_row,
            )
