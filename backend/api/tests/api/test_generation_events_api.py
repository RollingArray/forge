import asyncio
import json
from types import SimpleNamespace

import pytest

from fastapi import FastAPI

from app.api import generation as generation_api
from app.api.generation import dependencies as generation_dependencies
from app.interfaces.auth_user import AuthUser
from app.constants.generation_events import (
    GenerationEventType,
    TERMINAL_GENERATION_EVENT_TYPES,
)
from app.services.generation.events.event_broker import GenerationEventBroker


USER = AuthUser(
    user_id="test-user",
    email="test@example.com",
    display_name="Test User",
)

DATA_MODEL_ID = "test-model"
JOB_ID = "test-job"


def make_job(status="RUNNING"):
    payload = {
        "data_model_id": DATA_MODEL_ID,
        "job_id": JOB_ID,
        "status": status,
    }

    return SimpleNamespace(
        data_model_id=DATA_MODEL_ID,
        status=status,
        model_dump_json=lambda: json.dumps(payload),
    )


def configure_events_endpoint(monkeypatch, get_job, broker):
    monkeypatch.setattr(
        generation_dependencies,
        "data_model_access_service",
        SimpleNamespace(can_generate=lambda **kwargs: True),
    )
    monkeypatch.setattr(
        generation_dependencies,
        "generation_service",
        SimpleNamespace(get_job=get_job),
    )
    monkeypatch.setattr(
        generation_dependencies,
        "generation_event_broker",
        broker,
    )

    app = FastAPI()
    app.include_router(generation_api.router, prefix="/api/v1")
    app.dependency_overrides[
        generation_api.get_authenticated_user
    ] = lambda: USER

    return app


def test_events_endpoint_subscribes_before_refreshed_snapshot(
    monkeypatch,
    caplog,
):
    async def scenario():
        broker = GenerationEventBroker(diagnostics_enabled=True)
        job = make_job()
        calls = 0

        def get_job(**kwargs):
            nonlocal calls
            calls += 1

            if calls == 2:
                # This publication happens after subscription but during
                # the refreshed snapshot lookup.
                broker.publish(
                    data_model_id=DATA_MODEL_ID,
                    job_id=JOB_ID,
                    event_type="GENERATION_ACTIVITY",
                    data={"stage": "ENTITY_GENERATION"},
                )

            return job

        caplog.set_level("INFO", logger=generation_api.__name__)
        configure_events_endpoint(monkeypatch, get_job, broker)

        response = await generation_api.stream_generation_events(
            DATA_MODEL_ID,
            JOB_ID,
            USER,
        )

        iterator = response.body_iterator

        snapshot = await anext(iterator)
        assert "event: JOB_SNAPSHOT" in snapshot

        activity = await asyncio.wait_for(
            anext(iterator),
            timeout=2.0,
        )
        assert "event: GENERATION_ACTIVITY" in activity
        assert "ENTITY_GENERATION" in activity

        broker.publish(
            data_model_id=DATA_MODEL_ID,
            job_id=JOB_ID,
            event_type="GENERATION_COMPLETED",
            data={"status": "COMPLETED"},
        )

        terminal = await asyncio.wait_for(
            anext(iterator),
            timeout=2.0,
        )
        assert "event: GENERATION_COMPLETED" in terminal

        with pytest.raises(StopAsyncIteration):
            await anext(iterator)

        assert (DATA_MODEL_ID, JOB_ID) not in broker._subscribers

        summary_records = [
            record.message
            for record in caplog.records
            if "SSE stream summary" in record.message
        ]
        assert len(summary_records) == 1
        summary = summary_records[0]
        assert "JOB_SNAPSHOT=1" in summary
        assert "GENERATION_ACTIVITY=1" in summary
        assert "GENERATION_COMPLETED=1" in summary
        assert "keepalives=0" in summary
        assert "Initial generation job state=1" in summary
        assert "Final generation status=1" in summary

    asyncio.run(scenario())


def test_events_endpoint_closes_stream_after_live_pause(
    monkeypatch,
):
    async def scenario():
        broker = GenerationEventBroker()
        configure_events_endpoint(
            monkeypatch,
            lambda **kwargs: make_job("RUNNING"),
            broker,
        )

        response = await generation_api.stream_generation_events(
            DATA_MODEL_ID,
            JOB_ID,
            USER,
        )

        iterator = response.body_iterator

        snapshot = await anext(iterator)
        assert "event: JOB_SNAPSHOT" in snapshot
        assert "RUNNING" in snapshot

        broker.publish(
            data_model_id=DATA_MODEL_ID,
            job_id=JOB_ID,
            event_type="GENERATION_PAUSED",
            data={"status": "PAUSED"},
        )

        pause_event = await asyncio.wait_for(
            anext(iterator),
            timeout=2.0,
        )
        assert "event: GENERATION_PAUSED" in pause_event
        assert "PAUSED" in pause_event

        with pytest.raises(StopAsyncIteration):
            await asyncio.wait_for(
                anext(iterator),
                timeout=2.0,
            )

        assert (DATA_MODEL_ID, JOB_ID) not in broker._subscribers

    asyncio.run(scenario())

def test_events_endpoint_unsubscribes_for_terminal_snapshot(
    monkeypatch,
):
    async def scenario():
        broker = GenerationEventBroker()
        calls = 0

        def get_job(**kwargs):
            nonlocal calls
            calls += 1
            return make_job(
                "RUNNING" if calls == 1 else "COMPLETED"
            )

        configure_events_endpoint(monkeypatch, get_job, broker)

        response = await generation_api.stream_generation_events(
            DATA_MODEL_ID,
            JOB_ID,
            USER,
        )

        iterator = response.body_iterator

        snapshot = await anext(iterator)
        assert "event: JOB_SNAPSHOT" in snapshot
        assert "COMPLETED" in snapshot

        with pytest.raises(StopAsyncIteration):
            await anext(iterator)

        assert (DATA_MODEL_ID, JOB_ID) not in broker._subscribers

    asyncio.run(scenario())


def test_generation_event_vocabulary_values():
    assert {event.value for event in GenerationEventType} == {
        "JOB_SNAPSHOT",
        "GENERATION_STARTED",
        "GENERATION_ACTIVITY",
        "GENERATION_COMPLETED",
        "GENERATION_FAILED",
        "GENERATION_CANCELLED",
        "GENERATION_PAUSED",
        "CHUNK_PROGRESS",
        "CHUNK_COMMITTED",
        "ENTITY_COMPLETED",
        "SEMANTIC_CALL_PROGRESS",
    }


def test_terminal_generation_event_vocabulary_preserves_compatibility():
    assert TERMINAL_GENERATION_EVENT_TYPES == {
        GenerationEventType.GENERATION_COMPLETED,
        GenerationEventType.GENERATION_FAILED,
        GenerationEventType.GENERATION_CANCELLED,
        GenerationEventType.GENERATION_PAUSED,
    }


def test_sse_event_purpose_covers_current_publisher_events():
    from app.api.generation.events import _sse_event_purpose

    assert _sse_event_purpose(
        GenerationEventType.GENERATION_STARTED, {}
    ) == "Generation worker started"

    assert _sse_event_purpose(
        GenerationEventType.CHUNK_PROGRESS, {}
    ) == "Live chunk generation progress"

    assert _sse_event_purpose(
        GenerationEventType.SEMANTIC_CALL_PROGRESS, {}
    ) == "Live semantic attempt progress"


def test_sse_event_purpose_does_not_advertise_unpublished_semantic_start():
    from app.api.generation.events import _sse_event_purpose

    assert _sse_event_purpose("SEMANTIC_CALL_STARTED", {}) == (
        "Generation event"
    )
