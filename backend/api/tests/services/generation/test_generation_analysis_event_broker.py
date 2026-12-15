"""
File: test_generation_analysis_event_broker.py
Generation Analysis Event Broker Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies concurrent event delivery and subscriber isolation for analysis runs.

Responsibilities:
-----------------
- Test publication from worker threads.
- Verify subscriber isolation by analysis type and run identity.
- Check bounded queues and unsubscription behavior.
"""
import asyncio
import threading
from datetime import datetime, timezone

from app.models.generation_analysis_model import (
    GenerationAnalysisStatusRecord,
)
from app.services.generation_analysis_event_broker import (
    GenerationAnalysisEventBroker,
)


def make_record(
    *,
    analysis_type="validation",
    run_id="run-1",
    stage="initialization",
):
    now = datetime.now(timezone.utc)
    return GenerationAnalysisStatusRecord(
        data_model_id="model-1",
        job_id="job-1",
        analysis_type=analysis_type,
        status="RUNNING",
        run_id=run_id,
        attempt_count=1,
        created_at=now,
        queued_at=now,
        started_at=now,
        completed_at=None,
        updated_at=now,
        error=None,
        progress={
            "stage": stage,
            "status": "PROGRESS",
            "message": f"Progress at {stage}",
            "updated_at": now,
        },
    )


def test_publish_delivers_from_worker_thread():
    async def scenario():
        broker = GenerationAnalysisEventBroker()
        queue = broker.subscribe(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="validation",
            run_id="run-1",
        )

        worker = threading.Thread(
            target=lambda: broker.publish(make_record())
        )
        worker.start()

        event = await asyncio.wait_for(queue.get(), timeout=2)
        worker.join(timeout=2)

        assert not worker.is_alive()
        assert event.event_type == "ANALYSIS_STATUS"
        assert event.data["run_id"] == "run-1"
        assert event.data["analysis_type"] == "validation"

        broker.unsubscribe(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="validation",
            run_id="run-1",
            queue=queue,
        )

    asyncio.run(scenario())


def test_subscriptions_are_isolated_by_analysis_type_and_run():
    async def scenario():
        broker = GenerationAnalysisEventBroker()

        validation_queue = broker.subscribe(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="validation",
            run_id="run-1",
        )
        quality_queue = broker.subscribe(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="quality",
            run_id="run-1",
        )
        retry_queue = broker.subscribe(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="validation",
            run_id="run-2",
        )

        broker.publish(make_record())

        validation_event = await asyncio.wait_for(
            validation_queue.get(), timeout=2
        )
        assert validation_event.data["run_id"] == "run-1"
        assert quality_queue.empty()
        assert retry_queue.empty()

        for analysis_type, run_id, queue in (
            ("validation", "run-1", validation_queue),
            ("quality", "run-1", quality_queue),
            ("validation", "run-2", retry_queue),
        ):
            broker.unsubscribe(
                data_model_id="model-1",
                job_id="job-1",
                analysis_type=analysis_type,
                run_id=run_id,
                queue=queue,
            )

    asyncio.run(scenario())


def test_bounded_queue_retains_latest_snapshots():
    async def scenario():
        broker = GenerationAnalysisEventBroker(queue_size=2)
        queue = broker.subscribe(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="validation",
            run_id="run-1",
        )

        for stage in ("stage-1", "stage-2", "stage-3"):
            broker.publish(make_record(stage=stage))

        # Allow the scheduled callbacks to execute.
        await asyncio.sleep(0)

        assert queue.qsize() == 2

        first = await queue.get()
        second = await queue.get()

        assert first.data["progress"]["stage"] == "stage-2"
        assert second.data["progress"]["stage"] == "stage-3"

        broker.unsubscribe(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="validation",
            run_id="run-1",
            queue=queue,
        )

    asyncio.run(scenario())


def test_unsubscribe_removes_subscriber():
    async def scenario():
        broker = GenerationAnalysisEventBroker()
        queue = broker.subscribe(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="validation",
            run_id="run-1",
        )

        broker.unsubscribe(
            data_model_id="model-1",
            job_id="job-1",
            analysis_type="validation",
            run_id="run-1",
            queue=queue,
        )

        with broker._lock:
            assert (
                "model-1",
                "job-1",
                "validation",
                "run-1",
            ) not in broker._subscribers

    asyncio.run(scenario())
