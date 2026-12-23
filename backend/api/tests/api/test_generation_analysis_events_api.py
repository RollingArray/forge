"""
File: test_generation_analysis_events_api.py
Generation Analysis Events API Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies the event-streaming API for independent generation analysis runs.

Responsibilities:
-----------------
- Test initial analysis snapshots and live status events.
- Verify stream termination for completed and failed analyses.
- Check missing analysis, unsupported types, and access restrictions.
"""
import asyncio
from datetime import datetime, timezone

import pytest
from app.api import generation as generation_api
from app.api.generation import dependencies as generation_dependencies
from app.interfaces.auth_user import AuthUser
from app.models.generation_analysis_model import (
    GenerationAnalysisStatus,
    GenerationAnalysisStatusRecord,
)
from app.services.generation.analysis.event_broker import (
    GenerationAnalysisEventBroker,
)
from app.services.generation.analysis.status_store import (
    GenerationAnalysisStatusStore,
)
from fastapi import HTTPException

USER = AuthUser(
    user_id="test-user",
    email="test@example.com",
    display_name="Test User",
)

DATA_MODEL_ID = "test-model"
JOB_ID = "test-job"


def make_record(status="RUNNING", run_id="run-123", analysis_type="validation"):
    now = datetime.now(timezone.utc)
    return GenerationAnalysisStatusRecord(
        data_model_id=DATA_MODEL_ID,
        job_id=JOB_ID,
        analysis_type=analysis_type,
        status=status,
        run_id=run_id,
        attempt_count=1,
        created_at=now,
        queued_at=now,
        started_at=now,
        completed_at=now if status in {"COMPLETED", "FAILED"} else None,
        updated_at=now,
        error=None,
        progress=None,
    )


def configure_endpoint(monkeypatch, record, *, allowed=True):
    broker = GenerationAnalysisEventBroker()
    store = GenerationAnalysisStatusStore()

    monkeypatch.setattr(
        generation_dependencies,
        "data_model_access_service",
        type("Access", (), {
            "can_generate": staticmethod(lambda **kwargs: allowed)
        })(),
    )
    monkeypatch.setattr(
        generation_dependencies,
        "generation_service",
        type("Generation", (), {
            "get_job": staticmethod(
                lambda **kwargs: type(
                    "Job", (), {"data_model_id": DATA_MODEL_ID}
                )()
            )
        })(),
    )
    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_status_store",
        type("Store", (), {
            "get": staticmethod(lambda **kwargs: record)
        })(),
    )
    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_event_broker",
        broker,
    )
    return broker


def test_analysis_events_send_snapshot_and_close_for_terminal_record(monkeypatch):
    async def scenario():
        record = make_record(status="COMPLETED")
        broker = configure_endpoint(monkeypatch, record)

        response = await generation_api.stream_generation_analysis_events(
            DATA_MODEL_ID, JOB_ID, "validation", USER
        )

        iterator = response.body_iterator
        snapshot = await anext(iterator)

        assert "event: ANALYSIS_SNAPSHOT" in snapshot
        assert '"status":"COMPLETED"' in snapshot

        with pytest.raises(StopAsyncIteration):
            await anext(iterator)

        assert not broker._subscribers

    asyncio.run(scenario())


def test_analysis_events_stream_live_status_and_close_on_completion(monkeypatch):
    async def scenario():
        record = make_record()
        broker = configure_endpoint(monkeypatch, record)

        response = await generation_api.stream_generation_analysis_events(
            DATA_MODEL_ID, JOB_ID, "validation", USER
        )
        iterator = response.body_iterator

        snapshot = await anext(iterator)
        assert "event: ANALYSIS_SNAPSHOT" in snapshot

        completed = record.model_copy(
            update={"status": GenerationAnalysisStatus.COMPLETED, "completed_at": datetime.now(timezone.utc)}
        )

        # The broker publishes the complete persisted status snapshot.
        broker.publish(completed)

        event = await asyncio.wait_for(anext(iterator), timeout=2)
        assert "event: ANALYSIS_STATUS" in event
        assert '"status": "COMPLETED"' in event

        with pytest.raises(StopAsyncIteration):
            await anext(iterator)

        assert not broker._subscribers

    asyncio.run(scenario())


def test_analysis_events_reject_missing_analysis(monkeypatch):
    monkeypatch.setattr(
        generation_dependencies,
        "data_model_access_service",
        type("Access", (), {
            "can_generate": staticmethod(lambda **kwargs: True)
        })(),
    )
    monkeypatch.setattr(
        generation_dependencies,
        "generation_service",
        type("Generation", (), {
            "get_job": staticmethod(
                lambda **kwargs: type(
                    "Job", (), {"data_model_id": DATA_MODEL_ID}
                )()
            )
        })(),
    )
    monkeypatch.setattr(
        generation_dependencies,
        "generation_analysis_status_store",
        type("Store", (), {"get": staticmethod(lambda **kwargs: None)})(),
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            generation_api.stream_generation_analysis_events(
                DATA_MODEL_ID, JOB_ID, "validation", USER
            )
        )

    assert exc.value.status_code == 404


def test_analysis_events_enforce_data_model_access(monkeypatch):
    configure_endpoint(monkeypatch, make_record(), allowed=False)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            generation_api.stream_generation_analysis_events(
                DATA_MODEL_ID, JOB_ID, "validation", USER
            )
        )

    assert exc.value.status_code == 404


def test_analysis_events_reject_unsupported_analysis_type(monkeypatch):
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            generation_api.stream_generation_analysis_events(
                DATA_MODEL_ID, JOB_ID, "other", USER
            )
        )

    assert exc.value.status_code == 404
