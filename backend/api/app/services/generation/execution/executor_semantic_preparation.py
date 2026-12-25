"""Executor Semantic Preparation

Author:
-------
Ranjoy Sen

Purpose:
--------
Prepares entity-level VOCABULARY semantic values before row generation.

Responsibilities:
-----------------
- Determine the vocabulary semantic values required by an entity.
- Coordinate semantic generation and persistence components.
- Use the generation context and configured vocabulary size during preparation.
- Report preparation progress and failures through generation services."""

from __future__ import annotations

from time import perf_counter
from typing import Callable

from app.constants.specification_vocabulary import (
    SEMANTIC_MODE_UNIQUE,
    SEMANTIC_MODE_VOCABULARY,
    STRING_GENERATOR_SEMANTIC,
)

from app.constants.generation import SEMANTIC_VOCABULARY_SIZE
from app.models.generation_log_model import GenerationLogEntry
from app.services.ai.service import AIService
from app.services.generation.engine.context import GenerationContext
from app.services.generation.events.event_broker import GenerationEventBroker
from app.services.generation.persistence.log_store import GenerationLogStore
from app.services.generation.persistence.semantic_store import GenerationSemanticStore
from app.services.generation.execution.executor_errors import GenerationExecutionError
from app.services.generation.execution.executor_semantic_generation import ExecutorSemanticGeneration


class ExecutorSemanticPreparation:
    """Prepare entity-level VOCABULARY semantic values."""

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
        self._semantic_generation = ExecutorSemanticGeneration(
            ai_service=ai_service,
            semantic_store=semantic_store,
            event_broker=event_broker,
            generation_log_store=generation_log_store,
        )

    def prepare(
        self,
        *,
        entity: dict,
        target_rows: int,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        context: GenerationContext,
        entity_semantic_calls: list[dict[str, object]],
        before_semantic_call: Callable[[], None] | None,
    ) -> None:
        """Prepare all VOCABULARY semantic fields for one entity."""

        for field in entity.get("fields", []):
                        generation = field.get("generation") or {}

                        if generation.get("generator") != STRING_GENERATOR_SEMANTIC:
                            continue

                        parameters = generation.get("parameters") or {}
                        description = parameters.get("description")
                        mode = parameters.get("mode")

                        if not isinstance(description, str) or not description.strip():
                            raise GenerationExecutionError(
                                f"Semantic field {entity_name}.{field['name']} "
                                "is missing a valid description."
                            )

                        if not isinstance(mode, str) or not mode.strip():
                            raise GenerationExecutionError(
                                f"Semantic field {entity_name}.{field['name']} "
                                "is missing a valid mode."
                            )

                        normalized_mode = mode.strip().upper()

                        if normalized_mode == SEMANTIC_MODE_UNIQUE:
                            continue

                        if normalized_mode != SEMANTIC_MODE_VOCABULARY:
                            raise GenerationExecutionError(
                                f"Unsupported semantic generation mode "
                                f"{mode!r} for "
                                f"{entity_name}.{field['name']}."
                            )

                        effective_vocabulary_size = min(
                            SEMANTIC_VOCABULARY_SIZE,
                            target_rows,
                        )
                        if effective_vocabulary_size <= 0:
                            continue

                        persisted = self._semantic_store.get(
                            data_model_id=data_model_id,
                            job_id=job_id,
                            entity_name=entity_name,
                            field_name=field["name"],
                        )

                        if persisted is not None:
                            semantic_values = persisted.get("values", [])

                            if (
                                persisted.get("mode") != normalized_mode
                                or len(semantic_values) < effective_vocabulary_size
                            ):
                                raise GenerationExecutionError(
                                    f"Persisted semantic state is invalid for "
                                    f"{entity_name}.{field['name']}."
                                )
                        else:
                            semantic_values = self._semantic_generation.generate(
                                field=field,
                                description=description,
                                normalized_mode=normalized_mode,
                                effective_vocabulary_size=effective_vocabulary_size,
                                data_model_id=data_model_id,
                                job_id=job_id,
                                entity_name=entity_name,
                                entity_semantic_calls=entity_semantic_calls,
                            )

                        context.add_semantic_values(
                            entity_name=entity_name,
                            field_name=field["name"],
                            values=semantic_values,
                        )
