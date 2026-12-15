"""
File: test_generation_analysis_coordinator.py
Generation Analysis Coordinator Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies background scheduling and execution of independent analysis jobs.

Responsibilities:
-----------------
- Test validation and quality dispatch independently.
- Verify progress, completion, failure, and worker submission behavior.
- Check recovery fencing and rejection of invalid submissions.
"""
from pathlib import Path
from unittest.mock import Mock

import pytest

from app.services.generation_analysis_coordinator import (
    GenerationAnalysisCoordinator,
)
from app.services.generation_analysis_status_store import (
    GenerationAnalysisStatusStore,
)


@pytest.fixture
def setup_coordinator(tmp_path: Path):
    store = GenerationAnalysisStatusStore(root=tmp_path)
    validation = Mock()
    quality = Mock()
    coordinator = GenerationAnalysisCoordinator(
        status_store=store,
        validation_service=validation,
        quality_service=quality,
    )
    yield store, validation, quality, coordinator
    coordinator.shutdown()


def queue(store, analysis_type="validation"):
    return store.queue(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type=analysis_type,
    )[0]


def test_execute_validation_completes_only_validation(setup_coordinator):
    store, validation, quality, coordinator = setup_coordinator
    record = queue(store)

    result = coordinator.execute(record)

    assert result is not None
    assert result.status == "COMPLETED"
    validation.run.assert_called_once()
    validation_kwargs = validation.run.call_args.kwargs
    assert validation_kwargs["data_model_id"] == "model-1"
    assert validation_kwargs["job_id"] == "job-1"
    assert callable(validation_kwargs["progress_callback"])
    assert result.progress is not None
    assert result.progress.status == "COMPLETED"
    assert result.progress.stage == "complete"
    quality.run.assert_not_called()

    quality_status = store.get(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type="quality",
    )
    assert quality_status is None


def test_execute_quality_completes_only_quality(setup_coordinator):
    store, validation, quality, coordinator = setup_coordinator
    record = queue(store, "quality")

    result = coordinator.execute(record)

    assert result is not None
    assert result.status == "COMPLETED"
    quality.run.assert_called_once()
    quality_kwargs = quality.run.call_args.kwargs
    assert quality_kwargs["data_model_id"] == "model-1"
    assert quality_kwargs["job_id"] == "job-1"
    assert callable(quality_kwargs["progress_callback"])
    assert result.progress is not None
    assert result.progress.status == "COMPLETED"
    validation.run.assert_not_called()


def test_analysis_exception_is_persisted_as_failed(setup_coordinator):
    store, validation, _, coordinator = setup_coordinator
    validation.run.side_effect = RuntimeError("validation failed")
    record = queue(store)

    result = coordinator.execute(record)

    assert result is not None
    assert result.status == "FAILED"
    assert "RuntimeError: validation failed" in result.error


def test_recovered_run_fences_stale_record(setup_coordinator):
    store, validation, _, coordinator = setup_coordinator
    stale = queue(store)

    recovered = store.recover_active()
    assert len(recovered) == 1
    current = recovered[0]
    assert current.status == "QUEUED"
    assert current.run_id != stale.run_id

    assert coordinator.execute(stale) is None
    status = store.get(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type="validation",
    )
    assert status is not None and status.status == "QUEUED"
    validation.run.assert_not_called()

    result = coordinator.execute(current)
    assert result is not None and result.status == "COMPLETED"
    validation.run.assert_called_once()


def test_submit_runs_analysis_in_background(setup_coordinator):
    store, validation, _, coordinator = setup_coordinator
    record = queue(store)

    future = coordinator.submit(record)
    result = future.result(timeout=5)

    assert result is not None
    assert result.status == "COMPLETED"
    validation.run.assert_called_once()


def test_submit_rejects_non_queued_record(setup_coordinator):
    store, _, _, coordinator = setup_coordinator
    record = queue(store)
    running = store.mark_running(record)
    assert running is not None

    with pytest.raises(ValueError, match="Only QUEUED"):
        coordinator.submit(running)
