"""
File: controls.py
Title: Generation Job Control API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose cooperative controls for running generation jobs.

Responsibilities:
-----------------
- Request cooperative pauses at committed chunk boundaries.
- Request cooperative cancellation of generation jobs.
- Enforce data model generation access permissions.
- Preserve established response and error contracts.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.generation_model import GenerationJobResponse

from . import dependencies


router = APIRouter(tags=["Generation"])


@router.post(
    "/{data_model_id}/generation/{job_id}/pause",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_200_OK,
)
async def pause_generation_job(
    data_model_id: str,
    job_id: str,
    current_user: AuthUser = Depends(get_authenticated_user),
) -> GenerationJobResponse:
    """Request a cooperative pause at the next committed chunk boundary."""

    if not dependencies.data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=current_user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        return dependencies.generation_service.pause_job(
            data_model_id=data_model_id,
            job_id=job_id,
        )
    except ValueError as exc:
        code = (
            status.HTTP_404_NOT_FOUND
            if str(exc) == "Generation job not found."
            else status.HTTP_409_CONFLICT
        )
        raise HTTPException(status_code=code, detail=str(exc)) from exc

@router.post(
    "/{data_model_id}/generation/{job_id}/cancel",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_200_OK,
)
async def cancel_generation_job(
    data_model_id: str,
    job_id: str,
    current_user: AuthUser = Depends(get_authenticated_user),
) -> GenerationJobResponse:
    """Request cooperative cancellation at the next committed chunk boundary."""

    if not dependencies.data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=current_user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        return dependencies.generation_service.cancel_job(
            data_model_id=data_model_id,
            job_id=job_id,
        )
    except ValueError as exc:
        code = (
            status.HTTP_404_NOT_FOUND
            if str(exc) == "Generation job not found."
            else status.HTTP_409_CONFLICT
        )
        raise HTTPException(status_code=code, detail=str(exc)) from exc
