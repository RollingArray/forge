"""
File: jobs.py
Title: Generation Job API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose generation readiness and job lifecycle endpoints.

Responsibilities:
-----------------
- Retrieve generation readiness for authorized data models.
- Create, list, and retrieve generation jobs.
- Start generation jobs and schedule background execution.
- Record generation lifecycle activity.
"""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from app.core.authentication_dependency import get_authenticated_user
from app.constants.activity import ActivityType
from app.repositories.file_lock import FileLockTimeout
from app.interfaces.auth_user import AuthUser
from app.models.generation_model import (
    GenerationJobResponse,
    GenerationJobStatus,
    GenerationReadinessResponse,
)
from app.services.specification.validation.errors import SpecificationValidationError

from . import dependencies
from .execution import _execute_generation_job_and_record_activity


router = APIRouter(
    tags=["Generation"],
)


@router.get(
    "/{data_model_id}/generation/readiness",
    response_model=GenerationReadinessResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_readiness(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationReadinessResponse:
    """Return generation readiness for a Data Model."""

    if not dependencies.data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        readiness = dependencies.generation_service.get_readiness(
            data_model_id=data_model_id,
        )
    except SpecificationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=exc.result,
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if readiness is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return readiness

@router.post(
    "/{data_model_id}/generation",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_generation_job(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationJobResponse:
    """Create a generation job without executing it yet."""

    if not dependencies.data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        job = dependencies.generation_service.create_job(
            data_model_id=data_model_id,
            user_id=user.user_id,
        )
    except SpecificationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=exc.result,
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return job

@router.get(
    "/{data_model_id}/generation",
    response_model=list[GenerationJobResponse],
    status_code=status.HTTP_200_OK,
)
async def list_generation_jobs(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> list[GenerationJobResponse]:
    """List generation jobs for a data model the user can generate."""

    if not dependencies.data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return dependencies.generation_service.list_jobs(data_model_id=data_model_id)

@router.get(
    "/{data_model_id}/generation/{job_id}",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_job(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationJobResponse:
    """Return the current execution state of a generation job."""

    if not dependencies.data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = dependencies.generation_service.get_job(data_model_id=data_model_id, job_id=job_id)

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    return job

@router.post(
    "/{data_model_id}/generation/{job_id}/start",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_200_OK,
)
async def start_generation_job(
    data_model_id: str,
    job_id: str,
    background_tasks: BackgroundTasks,
    current_user: AuthUser = Depends(get_authenticated_user),
) -> GenerationJobResponse:
    if not dependencies.data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=current_user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    previous_job = dependencies.generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )
    previous_status = previous_job.status if previous_job is not None else None

    try:
        job = dependencies.generation_service.start_job(
            data_model_id=data_model_id,
            job_id=job_id,
        )
    except SpecificationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=exc.result,
        ) from exc
    except FileLockTimeout as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Generation job is already being prepared or executed. "
                "Please try again."
            ),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    if job.status in {
        GenerationJobStatus.PREPARING,
        GenerationJobStatus.RUNNING,
    }:
        if not job.attempt_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Generation job has no execution attempt ID.",
            )
        if previous_status in {
            GenerationJobStatus.CREATED,
            GenerationJobStatus.INTERRUPTED,
            GenerationJobStatus.FAILED,
            GenerationJobStatus.PARTIALLY_COMPLETED,
            GenerationJobStatus.PAUSED,
            GenerationJobStatus.CANCELLED,
        }:
            data_model = dependencies.data_model_repository.get_by_id_any(data_model_id)
            if data_model is not None:
                dependencies.activity_service.record(
                    owner_user_id=data_model.owner_user_id,
                    actor_user_id=current_user.user_id,
                    activity_type=ActivityType.GENERATION_STARTED,
                    title="Generation started",
                    description=(
                        f"Started generation for data model '{data_model.name}'"
                    ),
                    data_model_id=data_model_id,
                    job_id=job.job_id,
                    metadata={
                        "status": job.status.value,
                        "requested_rows": job.total_target_rows,
                        "resumed": (
                            previous_status
                            in {
                                GenerationJobStatus.INTERRUPTED,
                                GenerationJobStatus.FAILED,
                                GenerationJobStatus.PARTIALLY_COMPLETED,
                                GenerationJobStatus.PAUSED,
                                GenerationJobStatus.CANCELLED,
                            }
                        ),
                    },
                )

        background_tasks.add_task(
            _execute_generation_job_and_record_activity,
            data_model_id,
            job_id,
            job.attempt_id,
            current_user.user_id,
        )
    elif job.status == GenerationJobStatus.FAILED:
        data_model = dependencies.data_model_repository.get_by_id_any(data_model_id)
        if data_model is not None:
            dependencies.activity_service.record(
                owner_user_id=data_model.owner_user_id,
                actor_user_id=current_user.user_id,
                activity_type=ActivityType.GENERATION_FAILED,
                title="Generation failed",
                description=(
                    f"Generation for data model '{data_model.name}' failed "
                    f"before execution: {job.error or 'Unknown error'}"
                ),
                data_model_id=data_model_id,
                job_id=job.job_id,
                metadata={
                    "status": job.status.value,
                    "requested_rows": job.total_target_rows,
                    "generated_rows": job.total_generated_rows,
                    "error": job.error,
                },
            )

    return job
