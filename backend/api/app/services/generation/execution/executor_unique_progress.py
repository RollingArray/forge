"""Executor UNIQUE Semantic Progress

Author:
-------
Ranjoy Sen

Purpose:
--------
Records UNIQUE semantic call metrics and publishes provider progress.

Responsibilities:
-----------------
- Record semantic call metrics through the generation event broker.
- Publish provider progress for UNIQUE semantic generation.
- Keep progress reporting separate from semantic generation logic."""

from __future__ import annotations

from app.constants.generation_events import GenerationEventType
from app.services.generation.events.event_broker import GenerationEventBroker


class ExecutorUniqueSemanticProgress:
    """Record semantic call metrics and publish provider progress."""

    def __init__(
        self,
        *,
        event_broker: GenerationEventBroker | None,
        chunk_semantic_calls: dict[int, list[dict[str, object]]],
        entity_name: str,
        field_name: str,
        chunk_number: int,
        data_model_id: str,
        job_id: str,
    ) -> None:
        self._event_broker = event_broker
        self._chunk_semantic_calls = chunk_semantic_calls
        self._entity_name = entity_name
        self._field_name = field_name
        self._chunk_number = chunk_number
        self._data_model_id = data_model_id
        self._job_id = job_id
        self._semantic_call_number = 0

    def record_semantic_call(
        self,
        requested_count: int,
        returned_count: int,
        elapsed_seconds: float,
        refill: bool,
    ) -> None:
        self._semantic_call_number += 1
        call_number = self._semantic_call_number

        print(
            f"[SEMANTIC-CALL] "
            f"{self._entity_name}.{self._field_name} "
            f"chunk={self._chunk_number} "
            f"call={call_number} "
            f"requested={requested_count} "
            f"returned={returned_count} "
            f"elapsed={elapsed_seconds:.3f}s "
            f"refill={refill}",
            flush=True,
        )

        self._chunk_semantic_calls[self._chunk_number].append(
            {
                "field": self._field_name,
                "call_number": call_number,
                "requested_count": requested_count,
                "returned_count": returned_count,
                "elapsed_seconds": elapsed_seconds,
                "refill": refill,
            }
        )

    def publish_semantic_progress(
        self,
        progress: dict[str, object],
    ) -> None:
        if self._event_broker is None:
            return

        attempt_number = int(progress["attempt_number"])
        status = progress["status"]

        # Support both the new coordinator progress contract
        # and legacy provider-level events.
        calls_completed = progress.get("calls_completed")
        if calls_completed is None:
            calls_completed = (
                attempt_number
                if status == "COMPLETED"
                else max(0, attempt_number - 1)
            )

        event_data = {
            "entity_name": self._entity_name,
            "field_name": self._field_name,
            "chunk_number": self._chunk_number,
            "status": status,
            "attempt_number": attempt_number,
            "call_number": attempt_number,
            "calls_completed": calls_completed,
            "requested_count": progress["requested_count"],
            "returned_count": progress.get("returned_count"),
            "new_unique_count": progress.get("new_unique_count"),
            "duplicate_count": progress.get("duplicate_count"),
            "total_count": progress["total_count"],
            "total_unique_count": progress["total_unique_count"],
            "elapsed_seconds": progress.get("elapsed_seconds"),
            "refill": progress["refill"],
        }

        for key in (
            "estimated_calls_remaining",
            "estimated_total_calls",
            "is_estimate",
        ):
            if key in progress:
                event_data[key] = progress[key]

        self._event_broker.publish(
            data_model_id=self._data_model_id,
            job_id=self._job_id,
            event_type=GenerationEventType.SEMANTIC_CALL_PROGRESS,
            data=event_data,
        )
