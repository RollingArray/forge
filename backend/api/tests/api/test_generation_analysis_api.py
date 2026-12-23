"""
File: test_generation_analysis_api.py
Generation Analysis API Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies API behavior for queuing and retrieving independent generation analysis runs.

Responsibilities:
-----------------
- Test validation and quality analysis queue requests.
- Verify duplicate requests, status projections, and progress reporting.
- Check completed-job requirements and access control.
"""
import asyncio
from types import SimpleNamespace
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException

from app.api import generation as generation_api
from app.api.generation import dependencies as generation_dependencies
from app.interfaces.auth_user import AuthUser
from app.models.generation_model import GenerationJobStatus
from app.models.generation_analysis_model import GenerationAnalysisProgress


USER = AuthUser(
    user_id="test-user",
    email="test@example.com",
    display_name="Test User",
)

DATA_MODEL_ID = "test-model"
JOB_ID = "test-job"

ANALYSIS_ENDPOINTS = [
    (
        "validation",
        generation_api.run_generation_validation,
        generation_api.get_generation_validation_status,
    ),
    (
        "quality",
        generation_api.run_generation_quality,
        generation_api.get_generation_quality_status,
    ),
]


def make_job(status=GenerationJobStatus.COMPLETED):
    return SimpleNamespace(
        data_model_id=DATA_MODEL_ID,
        job_id=JOB_ID,
        status=status,
    )


def make_record(analysis_type, status="QUEUED"):
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        data_model_id=DATA_MODEL_ID,
        job_id=JOB_ID,
        analysis_type=analysis_type,
        status=status,
        run_id="run-123",
        attempt_count=1,
        queued_at=now,
        started_at=None,
        completed_at=None,
        error=None,
    )


def configure_common(monkeypatch, job=None, allowed=True):
    job = job or make_job()

    monkeypatch.setattr(
        generation_dependencies,
        "data_model_access_service",
        SimpleNamespace(can_generate=lambda **kwargs: allowed),
    )
    monkeypatch.setattr(
        generation_dependencies,
        "generation_service",
        SimpleNamespace(get_job=lambda **kwargs: job),
    )
    return job


@pytest.mark.parametrize(
    "analysis_type,post_endpoint,get_endpoint",
    ANALYSIS_ENDPOINTS,
)
def test_post_analysis_queues_and_returns_original_queue_record(
    monkeypatch,
    analysis_type,
    post_endpoint,
    get_endpoint,
):
    configure_common(monkeypatch)
    queued_record = make_record(analysis_type)
    latest_status = {"value": queued_record}
    submitted = []

    def queue(**kwargs):
        assert kwargs["analysis_type"] == analysis_type
        return queued_record, True

    def submit(record):
        submitted.append(record)
        # Simulate a fast worker updating persisted status before POST returns.
        latest_status["value"] = make_record(analysis_type, status="RUNNING")

    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_status_store",
        SimpleNamespace(
            queue=queue,
            get=lambda **kwargs: latest_status["value"],
        ),
    )
    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_coordinator",
        SimpleNamespace(submit=submit),
    )

    response = asyncio.run(
        post_endpoint(
            data_model_id=DATA_MODEL_ID,
            job_id=JOB_ID,
            user=USER,
        )
    )

    assert response.status == "QUEUED"
    assert response.analysis_type == analysis_type
    assert response.run_id == "run-123"
    assert len(submitted) == 1
    assert submitted[0] is queued_record


@pytest.mark.parametrize(
    "analysis_type,post_endpoint,get_endpoint",
    ANALYSIS_ENDPOINTS,
)
def test_duplicate_analysis_request_does_not_submit_another_worker(
    monkeypatch,
    analysis_type,
    post_endpoint,
    get_endpoint,
):
    configure_common(monkeypatch)
    existing_record = make_record(analysis_type, status="RUNNING")
    submitted = []

    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_status_store",
        SimpleNamespace(
            queue=lambda **kwargs: (existing_record, False),
            get=lambda **kwargs: existing_record,
        ),
    )
    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_coordinator",
        SimpleNamespace(submit=lambda record: submitted.append(record)),
    )

    response = asyncio.run(
        post_endpoint(
            data_model_id=DATA_MODEL_ID,
            job_id=JOB_ID,
            user=USER,
        )
    )

    assert response.status == "RUNNING"
    assert response.run_id == existing_record.run_id
    assert submitted == []


@pytest.mark.parametrize(
    "analysis_type,post_endpoint,get_endpoint",
    ANALYSIS_ENDPOINTS,
)
@pytest.mark.parametrize(
    "job_status",
    [
        GenerationJobStatus.CREATED,
        GenerationJobStatus.RUNNING,
        GenerationJobStatus.PARTIALLY_COMPLETED,
        GenerationJobStatus.FAILED,
    ],
)
def test_post_analysis_rejects_non_completed_generation(
    monkeypatch,
    analysis_type,
    post_endpoint,
    get_endpoint,
    job_status,
):
    configure_common(monkeypatch, job=make_job(status=job_status))
    queue_calls = []

    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_status_store",
        SimpleNamespace(
            queue=lambda **kwargs: queue_calls.append(kwargs),
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            post_endpoint(
                data_model_id=DATA_MODEL_ID,
                job_id=JOB_ID,
                user=USER,
            )
        )

    assert exc_info.value.status_code == 409
    assert queue_calls == []


@pytest.mark.parametrize(
    "analysis_type,post_endpoint,get_endpoint",
    ANALYSIS_ENDPOINTS,
)
def test_post_analysis_checks_access_before_queueing(
    monkeypatch,
    analysis_type,
    post_endpoint,
    get_endpoint,
):
    configure_common(monkeypatch, allowed=False)
    queue_calls = []

    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_status_store",
        SimpleNamespace(
            queue=lambda **kwargs: queue_calls.append(kwargs),
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            post_endpoint(
                data_model_id=DATA_MODEL_ID,
                job_id=JOB_ID,
                user=USER,
            )
        )

    assert exc_info.value.status_code == 404
    assert queue_calls == []


@pytest.mark.parametrize(
    "analysis_type,post_endpoint,get_endpoint",
    ANALYSIS_ENDPOINTS,
)
def test_analysis_status_returns_not_run_when_no_record_exists(
    monkeypatch,
    analysis_type,
    post_endpoint,
    get_endpoint,
):
    configure_common(monkeypatch)

    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_status_store",
        SimpleNamespace(get=lambda **kwargs: None),
    )

    response = asyncio.run(
        get_endpoint(
            data_model_id=DATA_MODEL_ID,
            job_id=JOB_ID,
            user=USER,
        )
    )

    assert response.status == "NOT_RUN"
    assert response.analysis_type == analysis_type
    assert response.run_id is None


def test_analysis_status_exposes_persisted_progress(monkeypatch):
    configure_common(monkeypatch)
    progress = GenerationAnalysisProgress(
        stage="identity_uniqueness",
        status="PROGRESS",
        message="Checking identity uniqueness",
        entity="Customer",
        completed=250000,
        total=1000000,
        unit="rows",
        updated_at=datetime.now(timezone.utc),
    )
    persisted_record = make_record("validation", status="RUNNING")
    persisted_record.progress = progress

    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_status_store",
        SimpleNamespace(get=lambda **kwargs: persisted_record),
    )

    response = asyncio.run(
        generation_api.get_generation_validation_status(
            data_model_id=DATA_MODEL_ID,
            job_id=JOB_ID,
            user=USER,
        )
    )

    assert response.status == "RUNNING"
    assert response.progress is not None
    assert response.progress.stage == "identity_uniqueness"
    assert response.progress.entity == "Customer"
    assert response.progress.completed == 250000
    assert response.progress.total == 1000000


def test_analysis_status_progress_is_null_when_not_run(monkeypatch):
    configure_common(monkeypatch)

    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_status_store",
        SimpleNamespace(get=lambda **kwargs: None),
    )

    response = asyncio.run(
        generation_api.get_generation_validation_status(
            data_model_id=DATA_MODEL_ID,
            job_id=JOB_ID,
            user=USER,
        )
    )

    assert response.status == "NOT_RUN"
    assert response.progress is None


@pytest.mark.parametrize(
    "analysis_type,post_endpoint,get_endpoint",
    ANALYSIS_ENDPOINTS,
)
def test_analysis_status_returns_persisted_record(
    monkeypatch,
    analysis_type,
    post_endpoint,
    get_endpoint,
):
    configure_common(monkeypatch)
    persisted_record = make_record(analysis_type, status="COMPLETED")
    persisted_record.completed_at = datetime.now(timezone.utc)

    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_status_store",
        SimpleNamespace(get=lambda **kwargs: persisted_record),
    )

    response = asyncio.run(
        get_endpoint(
            data_model_id=DATA_MODEL_ID,
            job_id=JOB_ID,
            user=USER,
        )
    )

    assert response.status == "COMPLETED"
    assert response.analysis_type == analysis_type
    assert response.run_id == persisted_record.run_id
    assert response.completed_at == persisted_record.completed_at
