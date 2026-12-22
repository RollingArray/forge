"""
File: test_generation_analysis_status_store.py
Generation Analysis Status Store Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies persistence and concurrency behavior for analysis lifecycle records.

Responsibilities:
-----------------
- Test queueing, retries, and independent validation and quality records.
- Verify progress updates and stale-run fencing.
- Check recovery, terminal-state protection, and concurrent worker leases.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

from app.models.generation_analysis_model import GenerationAnalysisProgress
from app.services.generation.analysis.status_store import (
    GenerationAnalysisStatusStore,
)


def make_store(tmp_path: Path) -> GenerationAnalysisStatusStore:
    return GenerationAnalysisStatusStore(root=tmp_path)


def queue(store, analysis_type="validation"):
    return store.queue(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type=analysis_type,
    )


def test_missing_status_returns_none(tmp_path):
    store = make_store(tmp_path)

    assert store.get(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type="validation",
    ) is None


def test_duplicate_queue_does_not_create_another_run(tmp_path):
    store = make_store(tmp_path)

    first, scheduled_first = queue(store)
    second, scheduled_second = queue(store)

    assert scheduled_first is True
    assert scheduled_second is False
    assert first.run_id == second.run_id
    assert second.attempt_count == 1


def test_failed_run_can_be_queued_again(tmp_path):
    store = make_store(tmp_path)

    first, _ = queue(store)
    running = store.mark_running(first)
    assert running is not None

    failed = store.fail(running, "analysis failed")
    assert failed is not None
    assert failed.status == "FAILED"

    second, scheduled = queue(store)

    assert scheduled is True
    assert second.run_id != first.run_id
    assert second.attempt_count == 2
    assert second.status == "QUEUED"
    assert second.error is None


def test_stale_run_cannot_complete_recovered_run(tmp_path):
    store = make_store(tmp_path)

    original, _ = queue(store)
    recovered = store.recover_active()

    assert len(recovered) == 1
    current = recovered[0]
    assert current.run_id != original.run_id

    assert store.mark_running(original) is None

    running = store.mark_running(current)
    assert running is not None
    assert store.complete(running) is not None


def test_recovery_requeues_running_record(tmp_path):
    store = make_store(tmp_path)

    queued, _ = queue(store)
    running = store.mark_running(queued)
    assert running is not None

    recovered = store.recover_active()

    assert len(recovered) == 1
    assert recovered[0].status == "QUEUED"
    assert recovered[0].run_id != running.run_id
    assert recovered[0].started_at is None


def test_recovery_leaves_completed_record_unchanged(tmp_path):
    store = make_store(tmp_path)

    queued, _ = queue(store)
    running = store.mark_running(queued)
    assert running is not None
    completed = store.complete(running)
    assert completed is not None

    assert store.recover_active() == []

    saved = store.get(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type="validation",
    )
    assert saved is not None
    assert saved.status == "COMPLETED"
    assert saved.run_id == completed.run_id


def test_validation_and_quality_have_independent_records(tmp_path):
    store = make_store(tmp_path)

    validation, _ = queue(store, "validation")
    quality, _ = queue(store, "quality")

    assert validation.run_id != quality.run_id
    assert store.get(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type="validation",
    ).status == "QUEUED"
    assert store.get(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type="quality",
    ).status == "QUEUED"



def test_progress_is_persisted_for_current_running_attempt(tmp_path):
    store = make_store(tmp_path)
    queued, _ = queue(store)
    running = store.mark_running(queued)
    assert running is not None

    progress = GenerationAnalysisProgress(
        stage="identity_uniqueness",
        status="PROGRESS",
        message="Checking identity uniqueness",
        entity="Customer",
        completed=250000,
        total=1000000,
        unit="rows",
        updated_at=store._now(),
    )

    updated = store.record_progress(running, progress)

    assert updated is not None
    assert updated.progress is not None
    assert updated.progress.stage == "identity_uniqueness"
    assert updated.progress.completed == 250000
    assert updated.progress.total == 1000000

    saved = store.get(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type="validation",
    )
    assert saved is not None
    assert saved.progress == updated.progress


def test_stale_run_cannot_overwrite_current_progress(tmp_path):
    store = make_store(tmp_path)
    original, _ = queue(store)
    running = store.mark_running(original)
    assert running is not None

    recovered = store.recover_active()
    assert len(recovered) == 1
    current = recovered[0]
    current_running = store.mark_running(current)
    assert current_running is not None

    progress = GenerationAnalysisProgress(
        stage="domain_validity",
        status="PROGRESS",
        message="Checking domain validity",
        updated_at=store._now(),
    )

    assert store.record_progress(running, progress) is None

    saved = store.get(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type="validation",
    )
    assert saved is not None
    assert saved.run_id == current.run_id
    assert saved.progress is None


def test_terminal_record_rejects_progress_updates(tmp_path):
    store = make_store(tmp_path)
    queued, _ = queue(store)
    running = store.mark_running(queued)
    assert running is not None
    completed = store.complete(running)
    assert completed is not None

    progress = GenerationAnalysisProgress(
        stage="complete",
        status="COMPLETED",
        message="Analysis completed",
        updated_at=store._now(),
    )

    assert store.record_progress(completed, progress) is None


def test_execution_lease_rejects_concurrent_worker(tmp_path):
    store = make_store(tmp_path)
    entered = Event()
    release = Event()

    def first_worker():
        with store.execution_lease(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="validation",
        ) as acquired:
            assert acquired is True
            entered.set()
            assert release.wait(timeout=5)

    def second_worker():
        assert entered.wait(timeout=5)
        with store.execution_lease(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="validation",
        ) as acquired:
            return acquired

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(first_worker)
        second = executor.submit(second_worker)

        try:
            assert second.result(timeout=5) is False
        finally:
            release.set()
            first.result(timeout=5)
