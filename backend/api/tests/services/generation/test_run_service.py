"""
File: test_run_service.py
Generation Run Service Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies generation execution coordination and result assembly.

Responsibilities:
-----------------
- Test completed, partially completed, and failed generation outcomes.
- Verify entity execution metrics in generation results.
- Check finalizing callback ordering and exception propagation.
"""
from types import SimpleNamespace

import pytest

from app.models.generation_model import GenerationJobStatus
from app.services.generation.execution.run_service import GenerationRunService


class FakeExecutor:
    def __init__(
        self,
        target_rows: int = 3,
        generated_rows: int = 3,
    ):
        self.target_rows = target_rows
        self.generated_rows = generated_rows

    def execute(self, **kwargs):
        entity = SimpleNamespace(
            entity_name="PRODUCT",
            target_rows=self.target_rows,
            generated_rows=self.generated_rows,
            elapsed_seconds=0.5,
            peak_memory_mb=12.0,
            vocabulary_semantic_calls=(),
            chunks=(),
        )
        return SimpleNamespace(
            generated_rows=self.generated_rows,
            target_rows=self.target_rows,
            elapsed_seconds=0.5,
            entities=(entity,),
        )


def run_generation(executor, **kwargs):
    service = GenerationRunService(executor=executor)
    return service.run(
        specification={
            "generation": {"seed": 42, "scenario": "NORMAL"},
            "entities": [],
        },
        plan=SimpleNamespace(),
        data_model_id="model-1",
        job_id="job-1",
        **kwargs,
    )


def test_full_generation_is_completed():
    result = run_generation(FakeExecutor())

    assert result.status == GenerationJobStatus.COMPLETED
    assert result.requested_rows == 3
    assert result.generated_rows == 3
    assert result.seed == 42
    assert result.scenario == "NORMAL"


def test_partial_generation_is_partially_completed():
    result = run_generation(
        FakeExecutor(target_rows=3, generated_rows=2),
    )

    assert result.status == GenerationJobStatus.PARTIALLY_COMPLETED
    assert result.requested_rows == 3
    assert result.generated_rows == 2


def test_generation_with_zero_rows_is_failed():
    result = run_generation(
        FakeExecutor(target_rows=3, generated_rows=0),
    )

    assert result.status == GenerationJobStatus.FAILED
    assert result.requested_rows == 3
    assert result.generated_rows == 0


def test_generation_result_contains_entity_execution_metrics():
    result = run_generation(FakeExecutor())

    assert len(result.entities) == 1

    entity = result.entities[0]
    assert entity.entity_name == "PRODUCT"
    assert entity.target_rows == 3
    assert entity.generated_rows == 3
    assert entity.elapsed_seconds == 0.5
    assert entity.peak_memory_mb == 12.0


class RecordingExecutor(FakeExecutor):
    def __init__(self, events):
        super().__init__()
        self.events = events

    def execute(self, **kwargs):
        self.events.append("execute")
        return super().execute(**kwargs)


def test_finalizing_callback_runs_after_execution():
    events = []
    service = GenerationRunService(
        executor=RecordingExecutor(events),
    )

    result = service.run(
        specification={
            "generation": {"seed": 42, "scenario": "NORMAL"},
            "entities": [],
        },
        plan=SimpleNamespace(),
        data_model_id="model-1",
        job_id="job-finalizing-order",
        on_generation_finalizing=lambda: events.append("finalizing"),
    )

    assert result.status == GenerationJobStatus.COMPLETED
    assert events == ["execute", "finalizing"]


def test_finalizing_callback_failure_propagates():
    events = []
    service = GenerationRunService(
        executor=RecordingExecutor(events),
    )

    def fail_finalization():
        events.append("finalizing")
        raise RuntimeError("Unable to persist FINALIZING transition")

    with pytest.raises(
        RuntimeError,
        match="Unable to persist FINALIZING transition",
    ):
        service.run(
            specification={
                "generation": {"seed": 42, "scenario": "NORMAL"},
                "entities": [],
            },
            plan=SimpleNamespace(),
            data_model_id="model-1",
            job_id="job-finalizing-failure",
            on_generation_finalizing=fail_finalization,
        )

    assert events == ["execute", "finalizing"]
