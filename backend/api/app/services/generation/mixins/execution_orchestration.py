"""Generation Execution Orchestration

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates generation execution and the callbacks that manage its lifecycle.

Responsibilities:
-----------------
- Invoke the generation executor for a reserved job.
- Coordinate generation control and finalization transitions.
- Handle chunk and entity completion callbacks.
- Route execution failures through the recovery handler.
- Collect execution resource information."""

import psutil

from app.models.generation_model import GenerationJobStatus
from app.services.generation.execution.executor import GenerationExecutor
from app.services.generation.execution.lifecycle import consume_generation_control_or_enter_finalizing
from app.services.generation.execution.progress import handle_generation_chunk_completed
from app.services.generation.execution.finalization import handle_generation_entity_completed
from app.services.generation.execution.recovery import handle_generation_execution_failure


class GenerationServiceExecutionOrchestrationMixin:
    """Coordinate generation execution and its callbacks."""

    def _execute_job_reserved_impl(
        self,
        *,
        data_model_id: str,
        job_id: str,
        _run_service_factory,
        _wait_for_e2e_gate,
        _control_stop_type,
        _format_sse_event_counts,
        _logger,
        _project_generation_entities,
    ) -> None:
        """Run generation using the reservation acquired by start_job."""

        job = self._get_or_load_job(
            data_model_id=data_model_id,
            job_id=job_id,
        )

        if job is None:
            return

        if job.data_model_id != data_model_id:
            return

        if job.status != GenerationJobStatus.RUNNING:
            return

        try:
            snapshot = self._get_job_input_snapshot(
                data_model_id=data_model_id,
                job_id=job_id,
            )
            specification = snapshot.specification
            self._validate_specification(specification)

            process = psutil.Process()
            peak_memory_bytes = process.memory_info().rss

            plan = self._generation_planner.build(
                specification=specification,
            )

            generation = specification.get("generation") or {}
            seed = generation.get("seed", 42)

            run_service = _run_service_factory(
                executor=GenerationExecutor(
                    seed=seed,
                    ai_service=self._get_job_ai_service(job),
                    checkpoint_store=self._checkpoint_store,
                    event_broker=self._event_broker,
                    generation_log_store=self._generation_log_store,
                ),
            )

            def consume_control_or_enter_finalizing(
                *,
                advance_to_finalizing: bool = False,
            ):
                return consume_generation_control_or_enter_finalizing(
                    job=job,
                    job_store=self._job_store,
                    control_store=self._control_store,
                    advance_to_finalizing=advance_to_finalizing,
                )

            def before_semantic_call() -> None:
                """Consume pending pause/cancel before another AI request."""
                consumed_status = consume_control_or_enter_finalizing()
                if consumed_status is not None:
                    raise _control_stop_type(consumed_status)

            def on_chunk_completed(
                entity_name: str,
                chunk_number: int,
                total_chunks: int,
                generated_rows: int,
                _chunk_rows: list[dict[str, object]],
                chunk_elapsed_seconds: float | None = None,
                chunk_peak_memory_mb: float | None = None,
                unique_semantic_calls: list[dict[str, object]] | None = None,
                vocabulary_semantic_calls: list[dict[str, object]] | None = None,
            ) -> None:
                consumed_status = handle_generation_chunk_completed(
                    entity_name=entity_name,
                    chunk_number=chunk_number,
                    total_chunks=total_chunks,
                    generated_rows=generated_rows,
                    _chunk_rows=_chunk_rows,
                    chunk_elapsed_seconds=chunk_elapsed_seconds,
                    chunk_peak_memory_mb=chunk_peak_memory_mb,
                    unique_semantic_calls=unique_semantic_calls,
                    vocabulary_semantic_calls=vocabulary_semantic_calls,
                    job=job,
                    checkpoint_store=self._checkpoint_store,
                    job_store=self._job_store,
                    event_broker=self._event_broker,
                    wait_for_e2e_gate=_wait_for_e2e_gate,
                    consume_control=consume_control_or_enter_finalizing,
                )
                if consumed_status is not None:
                    raise _control_stop_type(consumed_status)

            def on_generation_finalizing() -> None:
                consumed_status = consume_control_or_enter_finalizing(
                    advance_to_finalizing=True,
                )
                if consumed_status is not None:
                    raise _control_stop_type(consumed_status)

            def on_entity_completed(entity_run) -> None:
                handle_generation_entity_completed(
                    entity_run,
                    job=job,
                    checkpoint_store=self._checkpoint_store,
                    job_store=self._job_store,
                    event_broker=self._event_broker,
                    format_sse_event_counts=_format_sse_event_counts,
                    logger=_logger,
                )

            result = run_service.run(
                specification=specification,
                plan=plan,
                data_model_id=data_model_id,
                job_id=job_id,
                on_entity_completed=on_entity_completed,
                on_chunk_completed=on_chunk_completed,
                on_generation_finalizing=on_generation_finalizing,
                before_semantic_call=before_semantic_call,
            )

            peak_memory_bytes = max(
                peak_memory_bytes,
                process.memory_info().rss,
            )

            self._finalize_generation_result(
                job=job,
                result=result,
                process=process,
                peak_memory_bytes=peak_memory_bytes,
                _project_generation_entities=_project_generation_entities,
            )

        except _control_stop_type as stop:
            job = self._handle_generation_control_stop(
                job=job,
                stop=stop,
            )

        except Exception as exc:
            handle_generation_execution_failure(
                job,
                exc,
                checkpoint_store=self._checkpoint_store,
                job_store=self._job_store,
                generation_log_store=self._generation_log_store,
                publish_terminal_event=self._publish_terminal_event,
            )
