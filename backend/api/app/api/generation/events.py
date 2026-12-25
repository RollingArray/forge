"""
File: events.py
Title: Generation Event API

Author:
-------
Ranjoy Sen

Purpose:
--------
Stream live generation job events to connected API clients.

Responsibilities:
-----------------
- Authorize generation event stream access.
- Subscribe to generation job event notifications.
- Emit initial job snapshots and live generation events.
- Maintain SSE keepalives and subscriber cleanup.
- Record optional event stream diagnostics.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.constants.generation_events import (
    GenerationEventType,
    TERMINAL_GENERATION_EVENT_TYPES,
)
from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser

from . import dependencies


logger = logging.getLogger(__name__)

router = APIRouter(tags=["Generation"])


def _sse_event_purpose(event_type: str, data: dict) -> str:
    if event_type == GenerationEventType.GENERATION_ACTIVITY:
        return f"{data.get('stage', 'UNKNOWN')}:{data.get('status', 'UNKNOWN')}"
    return {
        GenerationEventType.JOB_SNAPSHOT: "Initial generation job state",
        GenerationEventType.GENERATION_STARTED: "Generation worker started",
        GenerationEventType.CHUNK_PROGRESS: "Live chunk generation progress",
        GenerationEventType.CHUNK_COMMITTED: "Live generated-row and checkpoint progress",
        GenerationEventType.ENTITY_COMPLETED: "Entity completion and progress",
        GenerationEventType.GENERATION_COMPLETED: "Final generation status",
        GenerationEventType.GENERATION_FAILED: "Generation failed",
        GenerationEventType.GENERATION_CANCELLED: "Generation cancelled",
        GenerationEventType.GENERATION_PAUSED: "Generation paused",
        GenerationEventType.SEMANTIC_CALL_PROGRESS: "Live semantic attempt progress",
    }.get(event_type, "Generation event")

@router.get(
    "/{data_model_id}/generation/{job_id}/events",
    status_code=status.HTTP_200_OK,
)
async def stream_generation_events(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> StreamingResponse:
    """Stream live generation events for one generation job."""

    if not dependencies.data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = dependencies.generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    async def event_stream() -> AsyncIterator[str]:
        """Subscribe before sending a fresh snapshot and subsequent events."""

        diagnostics_enabled = dependencies.generation_event_broker.diagnostics_enabled

        if diagnostics_enabled:
            stream_started_at = datetime.now(timezone.utc)
            yielded_by_type: dict[str, int] = {}
            purposes: dict[str, int] = {}
            keepalive_count = 0

        queue = dependencies.generation_event_broker.subscribe(
            data_model_id=data_model_id,
            job_id=job_id,
        )

        try:
            # Refresh after subscription so events published during this
            # lookup remain queued and cannot be lost before streaming.
            current_job = dependencies.generation_service.get_job(
                data_model_id=data_model_id,
                job_id=job_id,
            )

            if current_job is None or current_job.data_model_id != data_model_id:
                return

            snapshot_data = current_job.model_dump_json()

            if diagnostics_enabled:
                yielded_by_type[GenerationEventType.JOB_SNAPSHOT] = (
                    yielded_by_type.get(GenerationEventType.JOB_SNAPSHOT, 0) + 1
                )
                purpose = _sse_event_purpose(GenerationEventType.JOB_SNAPSHOT, {})
                purposes[purpose] = purposes.get(purpose, 0) + 1

            yield (
                "event: JOB_SNAPSHOT\n"
                f"data: {snapshot_data}\n\n"
            )

            if current_job.status in {
                "COMPLETED",
                "PARTIALLY_COMPLETED",
                "FAILED",
                "PAUSED",
                "CANCELLED",
            }:
                return

            while True:
                try:
                    event = await asyncio.wait_for(
                        queue.get(),
                        timeout=15.0,
                    )
                except asyncio.TimeoutError:
                    if diagnostics_enabled:
                        keepalive_count += 1

                    yield ": keepalive\n\n"
                    continue

                if diagnostics_enabled:
                    event_type = event.event_type
                    yielded_by_type[event_type] = (
                        yielded_by_type.get(event_type, 0) + 1
                    )
                    purpose = _sse_event_purpose(event_type, event.data)
                    purposes[purpose] = purposes.get(purpose, 0) + 1

                yield (
                    f"event: {event.event_type}\n"
                    f"data: {json.dumps(event.data)}\n\n"
                )

                if event.event_type in TERMINAL_GENERATION_EVENT_TYPES:
                    return
        finally:
            dependencies.generation_event_broker.unsubscribe(
                data_model_id=data_model_id,
                job_id=job_id,
                queue=queue,
            )

            if diagnostics_enabled:
                stream_ended_at = datetime.now(timezone.utc)
                yielded_summary = ", ".join(
                    f"{event_type}={count}"
                    for event_type, count in sorted(yielded_by_type.items())
                ) or "none"
                purpose_summary = ", ".join(
                    f"{purpose}={count}"
                    for purpose, count in sorted(purposes.items())
                ) or "none"
                logger.info(
                    "SSE stream summary "
                    "data_model_id=%s job_id=%s "
                    "started_at=%s ended_at=%s "
                    "yielded_frames={%s} purposes={%s} keepalives=%d",
                    data_model_id,
                    job_id,
                    stream_started_at.isoformat(),
                    stream_ended_at.isoformat(),
                    yielded_summary,
                    purpose_summary,
                    keepalive_count,
                )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
