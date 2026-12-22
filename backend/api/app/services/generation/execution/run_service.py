"""
File: run_service.py
Generation Run Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates the execution engine and assembles the generation result.

Responsibilities:
-----------------
- Invoke the generation executor with the supplied plan and callbacks.
- Run the finalizing lifecycle callback after execution.
- Convert executor output into generation entity and result models.
"""
from __future__ import annotations

from typing import Any, Callable

from app.models.generation_model import (
    GenerationSemanticCallProgress,
    GenerationChunkProgress,
    GenerationEntityResult,
    GenerationJobStatus,
    GenerationResult,
)
from app.services.generation.execution.executor import GenerationExecutor
from app.services.generation.planning.planner import GenerationPlan


class GenerationRunService:
    """Coordinate generation execution and assemble its result."""

    def __init__(
        self,
        *,
        executor: GenerationExecutor,
    ) -> None:
        self._executor = executor

    def run(
        self,
        *,
        specification: dict[str, Any],
        plan: GenerationPlan,
        data_model_id: str,
        job_id: str,
        on_entity_completed: Callable[[Any], None] | None = None,
        on_chunk_completed: Callable[
            [
                str,
                int,
                int,
                int,
                list[dict[str, Any]],
                float,
                float,
                list[dict[str, Any]],
                list[dict[str, object]],
            ],
            None,
        ] | None = None,
        on_generation_finalizing: Callable[[], None] | None = None,
        before_semantic_call: Callable[[], None] | None = None,
    ) -> GenerationResult:
        generation = specification.get("generation") or {}

        seed = generation.get("seed", 42)
        scenario = generation.get("scenario", "NORMAL")

        run = self._executor.execute(
            specification=specification,
            plan=plan,
            data_model_id=data_model_id,
            job_id=job_id,
            on_entity_completed=on_entity_completed,
            on_chunk_completed=on_chunk_completed,
            before_semantic_call=before_semantic_call,
        )

        # Persist the lifecycle transition before post-generation work.
        if on_generation_finalizing is not None:
            on_generation_finalizing()

        entities = [
            GenerationEntityResult(
                entity_name=entity.entity_name,
                target_rows=entity.target_rows,
                generated_rows=entity.generated_rows,
                elapsed_seconds=entity.elapsed_seconds,
                peak_memory_mb=entity.peak_memory_mb,
                throughput_rows_per_second=(
                    entity.generated_rows / entity.elapsed_seconds
                    if entity.elapsed_seconds
                    and entity.elapsed_seconds > 0
                    else None
                ),
                vocabulary_semantic_calls=list(entity.vocabulary_semantic_calls),
                chunks=[
                    GenerationChunkProgress(
                        chunk_number=chunk.chunk_number,
                        target_rows=chunk.target_rows,
                        generated_rows=chunk.generated_rows,
                        status=GenerationJobStatus.COMPLETED,
                        elapsed_seconds=chunk.elapsed_seconds,
                        peak_memory_mb=chunk.peak_memory_mb,
                        throughput_rows_per_second=(
                            chunk.generated_rows / chunk.elapsed_seconds
                            if chunk.elapsed_seconds
                            and chunk.elapsed_seconds > 0
                            else None
                        ),
                        unique_semantic_calls=[
                            GenerationSemanticCallProgress.model_validate(
                                call
                            )
                            for call in chunk.unique_semantic_calls
                        ],
                    )
                    for chunk in entity.chunks
                ],
            )
            for entity in run.entities
        ]

        if run.generated_rows == run.target_rows:
            status = GenerationJobStatus.COMPLETED
        elif run.generated_rows > 0:
            status = GenerationJobStatus.PARTIALLY_COMPLETED
        else:
            status = GenerationJobStatus.FAILED

        return GenerationResult(
            data_model_id=data_model_id,
            job_id=job_id,
            status=status,
            seed=seed,
            scenario=scenario,
            requested_rows=run.target_rows,
            generated_rows=run.generated_rows,
            elapsed_seconds=run.elapsed_seconds,
            entities=entities,
        )
