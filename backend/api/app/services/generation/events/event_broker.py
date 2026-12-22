"""File: event_broker.py

Generation Event Broker

Author:
-------
Ranjoy Sen

Purpose:
--------
Deliver generation events safely across worker and event-loop threads.

Responsibilities:
-----------------
- Register and remove generation event subscribers.
- Publish events to subscriber-owned event loops.
- Deliver events through asynchronous subscriber queues.
- Preserve public event broker and diagnostics configuration APIs.
"""


import asyncio
import logging
import os
import threading
from collections import OrderedDict, defaultdict
from dataclasses import dataclass
from typing import Any

from .event_diagnostics import GenerationEventDiagnosticsMixin


logger = logging.getLogger(__name__)

SSE_DIAGNOSTICS_ENABLED = os.getenv(
    "FORGE_SSE_DIAGNOSTICS", ""
).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class GenerationEvent:
    """One live generation event."""

    event_type: str
    data: dict[str, Any]


class GenerationEventBroker(GenerationEventDiagnosticsMixin):
    """Publish generation events safely across worker and event-loop threads."""

    def __init__(
        self,
        *,
        diagnostics_enabled: bool = False,
        max_diagnostic_jobs: int = 256,
    ) -> None:
        if max_diagnostic_jobs < 1:
            raise ValueError("max_diagnostic_jobs must be at least 1")

        self._subscribers: dict[
            tuple[str, str],
            dict[
                asyncio.Queue[GenerationEvent],
                asyncio.AbstractEventLoop,
            ],
        ] = defaultdict(dict)

        self._lock = threading.Lock()
        self._diagnostics_enabled = diagnostics_enabled
        self._max_diagnostic_jobs = max_diagnostic_jobs
        self._diagnostics: OrderedDict[
            tuple[str, str],
            dict[str, dict[str, Any]],
        ] = OrderedDict()
        self._active_diagnostic_jobs: dict[tuple[str, str], int] = {}









    def subscribe(
        self,
        data_model_id: str,
        job_id: str,
    ) -> asyncio.Queue[GenerationEvent]:
        """Register a queue owned by the caller's running event loop."""

        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[GenerationEvent] = asyncio.Queue()
        key = (data_model_id, job_id)

        with self._lock:
            self._subscribers[key][queue] = loop

        return queue

    def unsubscribe(
        self,
        data_model_id: str,
        job_id: str,
        queue: asyncio.Queue[GenerationEvent],
    ) -> None:
        """Remove a subscriber safely."""

        key = (data_model_id, job_id)

        with self._lock:
            subscribers = self._subscribers.get(key)

            if subscribers is None:
                return

            subscribers.pop(queue, None)

            if not subscribers:
                self._subscribers.pop(key, None)

    def publish(
        self,
        data_model_id: str,
        job_id: str,
        event_type: str,
        data: dict[str, Any],
    ) -> None:
        """Schedule event delivery on each subscriber's owning event loop."""

        event = GenerationEvent(
            event_type=event_type,
            data=data,
        )

        key = (data_model_id, job_id)

        with self._lock:
            subscribers = tuple(
                self._subscribers.get(key, {}).items()
            )

            if self._diagnostics_enabled:
                entity_name = str(data.get("entity_name") or "JOB")
                self._record_diagnostic_locked(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    metric="published",
                    event_type=event_type,
                    entity_name=entity_name,
                )

        for queue, loop in subscribers:
            try:
                loop.call_soon_threadsafe(
                    self._deliver,
                    queue,
                    event,
                    data_model_id,
                    job_id,
                )
                if self._diagnostics_enabled:
                    with self._lock:
                        self._record_diagnostic_locked(
                            data_model_id=data_model_id,
                            job_id=job_id,
                            metric="scheduled",
                            event_type=event_type,
                            entity_name=entity_name,
                        )
            except RuntimeError:
                if self._diagnostics_enabled:
                    with self._lock:
                        self._record_diagnostic_locked(
                            data_model_id=data_model_id,
                            job_id=job_id,
                            metric="schedule_failed",
                            event_type=event_type,
                            entity_name=entity_name,
                        )
                logger.warning(
                    "Unable to schedule generation event for closed "
                    "subscriber event loop data_model_id=%s job_id=%s "
                    "event_type=%s",
                    data_model_id,
                    job_id,
                    event_type,
                )

    def _deliver(
        self,
        queue: asyncio.Queue[GenerationEvent],
        event: GenerationEvent,
        data_model_id: str,
        job_id: str,
    ) -> None:
        """Deliver an event on the queue's owning event loop."""

        try:
            queue.put_nowait(event)
        except Exception:
            if self._diagnostics_enabled:
                entity_name = str(event.data.get("entity_name") or "JOB")
                with self._lock:
                    self._record_diagnostic_locked(
                        data_model_id=data_model_id,
                        job_id=job_id,
                        metric="delivery_failed",
                        event_type=event.event_type,
                        entity_name=entity_name,
                    )
            logger.exception(
                "Failed to deliver generation event "
                "data_model_id=%s job_id=%s event_type=%s",
                data_model_id,
                job_id,
                event.event_type,
            )
        else:
            if self._diagnostics_enabled:
                entity_name = str(event.data.get("entity_name") or "JOB")
                with self._lock:
                    self._record_diagnostic_locked(
                        data_model_id=data_model_id,
                        job_id=job_id,
                        metric="queued",
                        event_type=event.event_type,
                        entity_name=entity_name,
                    )
