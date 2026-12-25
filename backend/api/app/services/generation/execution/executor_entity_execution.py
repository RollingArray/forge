"""Generation Executor Entity Execution

Author:
-------
Ranjoy Sen

Purpose:
--------
Executes an individual entity within a generation plan.

Responsibilities:
-----------------
- Handle committed entity skipping and resume preparation.
- Coordinate semantic preparation and entity generation.
- Manage chunk lifecycle and artifact consolidation.
- Produce entity execution metrics and results.
"""

from __future__ import annotations

from time import perf_counter
from typing import Any

import psutil

from app.constants.generation_events import GenerationEventType
from app.models.generation_log_model import (
    GenerationLogEntry,
    GenerationLogStage,
    GenerationLogStatus,
)
from app.models.generation_model import GenerationSemanticCallProgress
from app.services.generation.engine.context import GenerationContext
from app.services.generation.engine.entity_generator import EntityGenerator
from app.services.generation.execution.executor_chunk_lifecycle import (
    ExecutorChunkLifecycle,
)
from app.services.generation.execution.executor_errors import GenerationExecutionError
from app.services.generation.execution.executor_relationship_mapping import (
    build_entity_relationships,
)
from app.services.generation.execution.run import GenerationEntityRun
from app.services.generation.planning.planner import GenerationPlan


class GenerationExecutorEntityExecutionMixin:
    """Execute one entity using the shared generation services."""

    def _execute_entity(
        self,
        *,
        index: int,
        total_entities: int,
        entity_name: str,
        entity: dict[str, Any],
        target_rows: int,
        total_chunks: int,
        checkpoint,
        chunk_size: int,
        data_model_id: str,
        job_id: str,
        context: GenerationContext,
        plan: GenerationPlan,
        foreign_keys_by_child: dict[str, list[dict[str, Any]]],
        before_semantic_call,
        on_chunk_completed,
    ) -> GenerationEntityRun:
        """Generate one entity or restore it when already committed."""

        if self._is_entity_fully_committed(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
            total_chunks=total_chunks,
        ):
            identity_fields = tuple((entity.get("identity") or {}).get("fields", []))
            field_types = {
                field["name"]: field.get("type")
                for field in entity.get("fields", [])
            }
            self._restore_entity_key_space(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
                identity_fields=identity_fields,
                field_types=field_types,
                context=context,
            )
            print(
                f"[{index:02d}/{total_entities:02d}] {entity_name:<20} "
                f"SKIPPED ({target_rows:,} rows already committed)",
                flush=True,
            )
            return GenerationEntityRun(
                entity_name=entity_name,
                target_rows=target_rows,
                generated_rows=target_rows,
            )

        activity = self._generation_log_store.append(
            data_model_id=data_model_id,
            job_id=job_id,
            entry=GenerationLogEntry(
                sequence=0,
                entity_name=entity_name,
                stage=GenerationLogStage.ENTITY_GENERATION,
                status=GenerationLogStatus.STARTED,
            ),
        )
        if self._event_broker is not None:
            self._event_broker.publish(
                data_model_id=data_model_id,
                job_id=job_id,
                event_type=GenerationEventType.GENERATION_ACTIVITY,
                data=activity.model_dump(mode="json", exclude_none=True),
            )

        entity_started_at = perf_counter()
        process = psutil.Process()
        entity_start_memory_bytes = process.memory_info().rss

        chunk_lifecycle = ExecutorChunkLifecycle(
            executor=self,
            before_semantic_call=before_semantic_call,
            context=context,
            data_model_id=data_model_id,
            entity=entity,
            entity_name=entity_name,
            entity_start_memory_bytes=entity_start_memory_bytes,
            job_id=job_id,
            target_rows=target_rows,
            checkpoint=checkpoint,
            chunk_size=chunk_size,
            process=process,
            on_chunk_completed=on_chunk_completed,
        )
        chunk_runs = chunk_lifecycle.chunk_runs
        entity_semantic_calls = chunk_lifecycle.entity_semantic_calls

        print(
            f"[{index:02d}/{total_entities:02d}] Generating "
            f"{entity_name:<20} {target_rows:>8,} rows...",
            flush=True,
        )

        missing_chunk_numbers = self._get_missing_chunks(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
            total_chunks=total_chunks,
        )
        entity_checkpoint = checkpoint.entities.get(entity_name)
        if entity_checkpoint is None:
            raise GenerationExecutionError(
                f"Entity {entity_name!r} is missing from the checkpoint."
            )

        is_resuming = bool(entity_checkpoint.chunks)

        self._semantic_preparation.prepare(
            entity=entity,
            target_rows=target_rows,
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
            context=context,
            entity_semantic_calls=entity_semantic_calls,
            before_semantic_call=before_semantic_call,
        )

        if is_resuming:
            identity_fields = tuple((entity.get("identity") or {}).get("fields", []))
            field_types = {
                field["name"]: field.get("type")
                for field in entity.get("fields", [])
            }
            self._restore_entity_key_space(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
                identity_fields=identity_fields,
                field_types=field_types,
                context=context,
            )

        mandatory_relationships, one_to_one_relationships = build_entity_relationships(plan=plan, entity_name=entity_name)
        generator = EntityGenerator(seed=self._seed)
        try:
            generated_rows = generator.generate(
                entity=entity,
                foreign_keys=foreign_keys_by_child.get(entity_name, []),
                context=context,
                mandatory_relationships=mandatory_relationships,
                one_to_one_relationships=one_to_one_relationships,
                chunk_size=chunk_size,
                start_chunk=1,
                chunk_numbers=missing_chunk_numbers,
                on_chunk_start=chunk_lifecycle.handle_chunk_start,
                on_chunk_completed=chunk_lifecycle.handle_chunk_completed,
                on_chunk_progress=chunk_lifecycle.handle_chunk_progress,
                on_field_activity=chunk_lifecycle.handle_field_activity,
            )
        except Exception as exc:
            print(
                f"[{index:02d}/{total_entities:02d}] "
                f"{entity_name:<20} FAILED: {exc}",
                flush=True,
            )
            raise

        self._artifact_writer.consolidate_entity(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
            attempt_id=checkpoint.attempt_id,
            fieldnames=[field["name"] for field in entity.get("fields", [])],
        )

        final_rss_bytes = process.memory_info().rss
        entity_elapsed_seconds = perf_counter() - entity_started_at

        print(
            f"[{index:02d}/{total_entities:02d}] "
            f"{entity_name:<20} OK ({generated_rows:,} rows)",
            flush=True,
        )

        durable_generated_rows = (
            self._get_durable_generated_rows(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
            )
            if is_resuming
            else generated_rows
        )

        entity_run = GenerationEntityRun(
            entity_name=entity_name,
            target_rows=target_rows,
            generated_rows=durable_generated_rows,
            elapsed_seconds=entity_elapsed_seconds,
            peak_memory_mb=chunk_lifecycle.entity_peak_memory_bytes / (1024 * 1024),
            vocabulary_semantic_calls=tuple(
                GenerationSemanticCallProgress.model_validate(call)
                for call in entity_semantic_calls
            ),
            chunks=tuple(chunk_runs),
        )

        activity = self._generation_log_store.append(
            data_model_id=data_model_id,
            job_id=job_id,
            entry=GenerationLogEntry(
                sequence=0,
                entity_name=entity_name,
                stage=GenerationLogStage.ENTITY_GENERATION,
                status=GenerationLogStatus.COMPLETED,
                generated_rows=durable_generated_rows,
                elapsed_seconds=entity_elapsed_seconds,
                throughput_rows_per_second=(
                    durable_generated_rows / entity_elapsed_seconds
                    if entity_elapsed_seconds > 0
                    else None
                ),
                peak_memory_mb=(
                    chunk_lifecycle.entity_peak_memory_bytes / (1024 * 1024)
                ),
            ),
        )
        if self._event_broker is not None:
            self._event_broker.publish(
                data_model_id=data_model_id,
                job_id=job_id,
                event_type=GenerationEventType.GENERATION_ACTIVITY,
                data=activity.model_dump(mode="json", exclude_none=True),
            )

        return entity_run
