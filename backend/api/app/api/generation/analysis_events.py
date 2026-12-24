"""
File: analysis_events.py
Title: Generation Analysis Event API

Author:
-------
Ranjoy Sen

Purpose:
--------
Stream validation and quality analysis status updates to API clients.

Responsibilities:
-----------------
- Validate analysis stream requests and job access.
- Subscribe to the active analysis run event stream.
- Emit persisted analysis snapshots and live status events.
- Handle run replacement, keepalives, and subscriber cleanup.
"""

import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.generation_analysis_status_record_model import GenerationAnalysisStatus

from . import dependencies
from .analysis import _require_analysis_job


router = APIRouter(tags=["Generation"])


@router.get(
    "/{data_model_id}/generation/{job_id}/{analysis_type}/events",
    status_code=status.HTTP_200_OK,
)
async def stream_generation_analysis_events(
    data_model_id: str,
    job_id: str,
    analysis_type: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> StreamingResponse:
    """Stream persisted validation or quality analysis status updates."""

    if analysis_type not in {"validation", "quality"}:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis stream not found.",
        )

    _require_analysis_job(
        data_model_id=data_model_id,
        job_id=job_id,
        user=user,
    )

    initial_record = dependencies.generation_analysis_status_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
    )
    if initial_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis has not been started.",
        )

    async def event_stream() -> AsyncIterator[str]:
        """Subscribe to the current run before refreshing its snapshot."""

        current_record = initial_record
        queue = None
        subscribed_run_id = None

        try:
            # A retry may replace the run between the initial lookup and
            # subscription. Re-subscribe until the refreshed record matches.
            while True:
                subscribed_run_id = current_record.run_id
                queue = dependencies.generation_analysis_event_broker.subscribe(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    analysis_type=analysis_type,
                    run_id=subscribed_run_id,
                )

                refreshed = dependencies.generation_analysis_status_store.get(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    analysis_type=analysis_type,
                )

                if refreshed is None:
                    return

                if refreshed.run_id == subscribed_run_id:
                    current_record = refreshed
                    break

                dependencies.generation_analysis_event_broker.unsubscribe(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    analysis_type=analysis_type,
                    run_id=subscribed_run_id,
                    queue=queue,
                )
                queue = None
                current_record = refreshed

            yield (
                "event: ANALYSIS_SNAPSHOT\n"
                f"data: {current_record.model_dump_json()}\n\n"
            )

            if current_record.status in (
                GenerationAnalysisStatus.COMPLETED,
                GenerationAnalysisStatus.FAILED,
            ):
                return

            while True:
                try:
                    event = await asyncio.wait_for(
                        queue.get(),
                        timeout=15.0,
                    )
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue

                yield (
                    f"event: {event.event_type}\n"
                    f"data: {json.dumps(event.data)}\n\n"
                )

                if event.data.get("status") in (
                    GenerationAnalysisStatus.COMPLETED.value,
                    GenerationAnalysisStatus.FAILED.value,
                ):
                    return

        finally:
            if queue is not None and subscribed_run_id is not None:
                dependencies.generation_analysis_event_broker.unsubscribe(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    analysis_type=analysis_type,
                    run_id=subscribed_run_id,
                    queue=queue,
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
