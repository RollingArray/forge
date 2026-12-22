"""
File: test_generation_quality_analysis_service.py
Generation Quality Analysis Service Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies independent quality analysis using completed generation artifacts.

Responsibilities:
-----------------
- Test use of immutable snapshots and persistence of quality reports.
- Verify quality analysis does not require a validation report.
- Check readiness failures, analysis failures, and unavailable timing data.
"""
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.services.generation.analysis.quality_service import (
    GenerationQualityAnalysisService,
)


def build_service():
    started_at = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)
    completed_at = datetime(2026, 12, 14, 10, 2, tzinfo=timezone.utc)

    job = SimpleNamespace(
        total_generated_rows=100,
        started_at=started_at,
        completed_at=completed_at,
    )

    snapshot = SimpleNamespace(
        specification={"generation": {"seed": 42}, "entities": []},
    )
    plan = SimpleNamespace(entities=[])

    context = SimpleNamespace(
        job=job,
        snapshot=snapshot,
        plan=plan,
    )

    readiness = MagicMock()
    readiness.require_ready.return_value = context

    quality_service = MagicMock()
    quality_service.build_quality_profile.return_value = {
        "population_fidelity": {"fidelity_rate": 1.0},
        "distribution_fidelity": {},
        "relationship_fidelity": {},
        "identity_space_utilization": {},
        "statistical_fidelity": {},
        "performance": {"available": True},
    }

    quality_store = MagicMock()

    service = GenerationQualityAnalysisService(
        readiness_service=readiness,
        quality_service=quality_service,
        quality_store=quality_store,
    )

    return (
        service,
        readiness,
        quality_service,
        quality_store,
        context,
    )


def test_run_uses_snapshot_and_persists_independent_quality_report():
    service, readiness, engine, store, context = build_service()

    report = service.run(
        data_model_id="model-1",
        job_id="job-1",
    )

    readiness.require_ready.assert_called_once_with(
        data_model_id="model-1",
        job_id="job-1",
    )

    engine.build_quality_profile.assert_called_once_with(
        specification=context.snapshot.specification,
        plan=context.plan,
        data_model_id="model-1",
        job_id="job-1",
        total_generated_rows=100,
        elapsed_seconds=120.0,
    )

    assert "validation" not in report

    store.save.assert_called_once_with(
        data_model_id="model-1",
        job_id="job-1",
        quality=report,
    )


def test_quality_can_run_without_any_validation_report():
    service, _, engine, store, _ = build_service()

    service.run(data_model_id="model-1", job_id="job-1")

    assert engine.build_quality_profile.called
    assert store.save.called


def test_readiness_failure_prevents_quality_analysis():
    service, readiness, engine, store, _ = build_service()
    readiness.require_ready.side_effect = ValueError("Job is not ready")

    try:
        service.run(data_model_id="model-1", job_id="job-1")
    except ValueError as exc:
        assert str(exc) == "Job is not ready"
    else:
        raise AssertionError("Expected readiness failure")

    engine.build_quality_profile.assert_not_called()
    store.save.assert_not_called()


def test_quality_failure_does_not_persist_partial_report():
    service, _, engine, store, _ = build_service()
    engine.build_quality_profile.side_effect = RuntimeError(
        "Quality analysis failed"
    )

    try:
        service.run(data_model_id="model-1", job_id="job-1")
    except RuntimeError as exc:
        assert str(exc) == "Quality analysis failed"
    else:
        raise AssertionError("Expected quality analysis failure")

    store.save.assert_not_called()


def test_missing_execution_timestamps_produce_unavailable_elapsed_time():
    service, _, engine, _, context = build_service()
    context.job.started_at = None
    context.job.completed_at = None

    service.run(data_model_id="model-1", job_id="job-1")

    assert (
        engine.build_quality_profile.call_args.kwargs["elapsed_seconds"]
        is None
    )
