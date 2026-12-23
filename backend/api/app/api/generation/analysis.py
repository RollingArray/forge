"""
File: analysis.py
Title: Generation Analysis API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose validation and quality analysis lifecycle endpoints.

Responsibilities:
-----------------
- Validate generation job access before analysis operations.
- Map analysis records into API status responses.
- Queue validation and quality analysis independently.
- Retrieve the status of queued analysis operations.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.generation_model import (
    GenerationAnalysisStatusResponse,
    GenerationJobStatus,
)

from . import dependencies


router = APIRouter(tags=["Generation"])


def _require_analysis_job(
    *,
    data_model_id: str,
    job_id: str,
    user: AuthUser,
):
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
    return job

def _analysis_status_response_from_record(
    *,
    data_model_id: str,
    job_id: str,
    analysis_type: str,
    record,
) -> GenerationAnalysisStatusResponse:
    if record is None:
        return GenerationAnalysisStatusResponse(
            data_model_id=data_model_id,
            job_id=job_id,
            analysis_type=analysis_type,
            status="NOT_RUN",
        )

    return GenerationAnalysisStatusResponse(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
        status=record.status,
        run_id=record.run_id,
        attempt_count=record.attempt_count,
        queued_at=record.queued_at,
        started_at=record.started_at,
        completed_at=record.completed_at,
        error=record.error,
        progress=getattr(record, "progress", None),
    )

def _analysis_status_response(
    *,
    data_model_id: str,
    job_id: str,
    analysis_type: str,
) -> GenerationAnalysisStatusResponse:
    record = dependencies.generation_analysis_status_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
    )
    return _analysis_status_response_from_record(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
        record=record,
    )

def _queue_generation_analysis(
    *,
    data_model_id: str,
    job_id: str,
    analysis_type: str,
    user: AuthUser,
) -> GenerationAnalysisStatusResponse:
    job = _require_analysis_job(
        data_model_id=data_model_id,
        job_id=job_id,
        user=user,
    )
    if job.status != GenerationJobStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Analysis is available only after generation is completed.",
        )

    record, should_schedule = dependencies.generation_analysis_status_store.queue(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
    )
    if should_schedule:
        dependencies.generation_analysis_coordinator.submit(record)

    return _analysis_status_response_from_record(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
        record=record,
    )

@router.post(
    "/{data_model_id}/generation/{job_id}/validation",
    response_model=GenerationAnalysisStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def run_generation_validation(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationAnalysisStatusResponse:
    """Queue validation explicitly, without changing generation state."""
    return _queue_generation_analysis(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type="validation",
        user=user,
    )

@router.get(
    "/{data_model_id}/generation/{job_id}/validation/status",
    response_model=GenerationAnalysisStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_validation_status(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationAnalysisStatusResponse:
    _require_analysis_job(
        data_model_id=data_model_id,
        job_id=job_id,
        user=user,
    )
    return _analysis_status_response(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type="validation",
    )

@router.post(
    "/{data_model_id}/generation/{job_id}/quality",
    response_model=GenerationAnalysisStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def run_generation_quality(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationAnalysisStatusResponse:
    """Queue quality analysis explicitly, independently of validation."""
    return _queue_generation_analysis(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type="quality",
        user=user,
    )

@router.get(
    "/{data_model_id}/generation/{job_id}/quality/status",
    response_model=GenerationAnalysisStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_quality_status(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationAnalysisStatusResponse:
    _require_analysis_job(
        data_model_id=data_model_id,
        job_id=job_id,
        user=user,
    )
    return _analysis_status_response(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type="quality",
    )
