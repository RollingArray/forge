"""Generation Executor

Author:
-------
Ranjoy Sen

Purpose:
--------
Executes a FORGE generation plan in dependency-safe entity order.

Responsibilities:
-----------------
- Coordinate execution of planned entities through the generation context.
- Delegate entity generation and chunk lifecycle handling to focused components.
- Track execution timing and resource measurements.
- Return the generation run produced by the execution pipeline."""
from __future__ import annotations
from time import perf_counter
from typing import Any, Callable
from app.services.generation.engine.context import GenerationContext
from app.services.generation.execution.run import GenerationEntityRun, GenerationRun
from app.services.generation.planning.planner import GenerationPlan
from app.services.generation.execution.executor_errors import GenerationExecutionError
from app.services.generation.execution.executor_support import GenerationExecutorSupport
from app.services.generation.execution.executor_entity_execution import GenerationExecutorEntityExecutionMixin

def _incremental_rss_bytes(baseline_bytes: int, observed_bytes: int) -> int:
    """Return RSS growth above the entity's starting baseline."""
    return max(0, observed_bytes - baseline_bytes)

class GenerationExecutor(GenerationExecutorEntityExecutionMixin, GenerationExecutorSupport):
    """Execute entities in dependency-safe production order."""









    def execute(self, *, specification: dict[str, Any], plan: GenerationPlan, data_model_id: str, job_id: str, on_entity_completed: Callable[[GenerationEntityRun], None] | None=None, on_chunk_completed: Callable[[str, int, int, int, list[dict[str, Any]], float, float, list[dict[str, Any]], list[dict[str, object]]], None] | None=None, before_semantic_call: Callable[[], None] | None=None) -> GenerationRun:
        """Generate every entity in the supplied generation plan."""
        started_at = perf_counter()
        context = GenerationContext()
        entity_runs: list[GenerationEntityRun] = []
        checkpoint = self._checkpoint_store.get(data_model_id=data_model_id, job_id=job_id)
        if checkpoint is None:
            raise GenerationExecutionError(f'Generation checkpoint is missing for job: {job_id}')
        chunk_size = checkpoint.chunk_size
        if not isinstance(chunk_size, int) or isinstance(chunk_size, bool) or chunk_size <= 0:
            raise GenerationExecutionError(f'Invalid generation checkpoint chunk size: {chunk_size!r}')
        self._artifact_writer.initialize_job(data_model_id, job_id)
        entities_by_name = {entity['name']: entity for entity in specification.get('entities', [])}
        foreign_keys_by_child: dict[str, list[dict[str, Any]]] = {}
        for foreign_key in specification.get('foreign_keys', []):
            child_entity = foreign_key['source']['entity']
            foreign_keys_by_child.setdefault(child_entity, []).append({'child_entity': child_entity, 'child_fields': foreign_key['source']['fields'], 'parent_entity': foreign_key['target']['entity'], 'parent_fields': foreign_key['target']['fields']})
        total_entities = len(plan.generation_order)
        for index, entity_name in enumerate(plan.generation_order, start=1):
            entity = entities_by_name.get(entity_name)
            if entity is None:
                raise GenerationExecutionError(
                    f"Entity {entity_name!r} is missing from the specification."
                )

            target_rows = (entity.get("population") or {}).get("count", 0)
            total_chunks = (
                (target_rows + chunk_size - 1) // chunk_size
                if target_rows > 0
                else 0
            )

            entity_run = self._execute_entity(
                index=index,
                total_entities=total_entities,
                entity_name=entity_name,
                entity=entity,
                target_rows=target_rows,
                total_chunks=total_chunks,
                checkpoint=checkpoint,
                chunk_size=chunk_size,
                data_model_id=data_model_id,
                job_id=job_id,
                context=context,
                plan=plan,
                foreign_keys_by_child=foreign_keys_by_child,
                before_semantic_call=before_semantic_call,
                on_chunk_completed=on_chunk_completed,
            )
            entity_runs.append(entity_run)
            if on_entity_completed is not None:
                on_entity_completed(entity_run)
        elapsed_seconds = perf_counter() - started_at
        return GenerationRun(context=context, elapsed_seconds=elapsed_seconds, entities=tuple(entity_runs))
