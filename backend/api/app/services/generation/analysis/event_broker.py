"""
File: generation_analysis_event_broker.py
Generation Analysis Event Broker

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides thread-safe event delivery for independent validation and quality analysis runs.

Responsibilities:
-----------------
- Manage subscribers using analysis and run identity.
- Publish analysis status and progress events to active subscribers.
- Bound subscriber queues and support safe unsubscription.
"""

import asyncio
import logging
import threading
from dataclasses import dataclass
from typing import Any

from app.models.generation_analysis_model import GenerationAnalysisStatusRecord


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GenerationAnalysisEvent:
    """One complete, persisted analysis status update."""

    event_type: str
    data: dict[str, Any]


class GenerationAnalysisEventBroker:
    """Deliver analysis status snapshots to run-specific SSE subscribers."""

    def __init__(self, *, queue_size: int = 8) -> None:
        if queue_size < 1:
            raise ValueError("queue_size must be at least 1.")

        self._queue_size = queue_size
        self._subscribers: dict[
            tuple[str, str, str, str],
            dict[
                asyncio.Queue[GenerationAnalysisEvent],
                asyncio.AbstractEventLoop,
            ],
        ] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _key(
        data_model_id: str,
        job_id: str,
        analysis_type: str,
        run_id: str,
    ) -> tuple[str, str, str, str]:
        return data_model_id, job_id, analysis_type, run_id

    def subscribe(
        self,
        *,
        data_model_id: str,
        job_id: str,
        analysis_type: str,
        run_id: str,
    ) -> asyncio.Queue[GenerationAnalysisEvent]:
        """Register a bounded queue on the caller's running event loop."""

        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[GenerationAnalysisEvent] = asyncio.Queue(
            maxsize=self._queue_size
        )
        key = self._key(data_model_id, job_id, analysis_type, run_id)

        with self._lock:
            self._subscribers.setdefault(key, {})[queue] = loop

        return queue

    def unsubscribe(
        self,
        *,
        data_model_id: str,
        job_id: str,
        analysis_type: str,
        run_id: str,
        queue: asyncio.Queue[GenerationAnalysisEvent],
    ) -> None:
        """Remove a subscriber."""

        key = self._key(data_model_id, job_id, analysis_type, run_id)

        with self._lock:
            subscribers = self._subscribers.get(key)
            if subscribers is None:
                return

            subscribers.pop(queue, None)
            if not subscribers:
                self._subscribers.pop(key, None)

    def publish(self, record: GenerationAnalysisStatusRecord) -> None:
        """Publish a persisted status snapshot to subscribers of this run."""

        key = self._key(
            record.data_model_id,
            record.job_id,
            record.analysis_type,
            record.run_id,
        )
        event = GenerationAnalysisEvent(
            event_type="ANALYSIS_STATUS",
            data=record.model_dump(mode="json"),
        )

        with self._lock:
            subscribers = tuple(self._subscribers.get(key, {}).items())

        for queue, loop in subscribers:
            try:
                loop.call_soon_threadsafe(self._deliver, queue, event)
            except RuntimeError:
                logger.warning(
                    "Unable to schedule analysis event for closed subscriber "
                    "event loop data_model_id=%s job_id=%s analysis_type=%s "
                    "run_id=%s",
                    record.data_model_id,
                    record.job_id,
                    record.analysis_type,
                    record.run_id,
                )

    @staticmethod
    def _deliver(
        queue: asyncio.Queue[GenerationAnalysisEvent],
        event: GenerationAnalysisEvent,
    ) -> None:
        """Deliver on the queue's owning event loop; retain the newest state."""

        try:
            if queue.full():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass

            queue.put_nowait(event)
        except Exception:
            logger.exception("Failed to deliver generation analysis event")
