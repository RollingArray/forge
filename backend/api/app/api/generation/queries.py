"""
File: queries.py
Title: Generation Query API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose read-only generation execution, validation, and quality queries.

Responsibilities:
-----------------
- Retrieve generation execution summaries.
- Retrieve detailed validation results and validation metrics.
- Retrieve measured generation quality dimensions.
- Provide compact quality metrics for the Results interface.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.generation_model import (
    GenerationExecutionSummaryResponse,
    GenerationEntityStatus,
    GenerationValidationResponse,
    GenerationValidationSummary,
    GenerationValidationSummaryResponse,
    GenerationQualityDimensions,
    GenerationQualityResponse,
    GenerationQualityMetricSummary,
    GenerationQualitySummaryResponse,
)

from . import dependencies


router = APIRouter(tags=["Generation"])


@router.get(
    "/{data_model_id}/generation/{job_id}/execution/summary",
    response_model=GenerationExecutionSummaryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_execution_summary(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationExecutionSummaryResponse:
    """Return compact execution metrics for the Results summary screen."""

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

    entities = job.entities
    return GenerationExecutionSummaryResponse(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        status=job.status,
        total_target_rows=job.total_target_rows,
        total_generated_rows=job.total_generated_rows,
        elapsed_seconds=job.elapsed_seconds,
        peak_memory_mb=job.peak_memory_mb,
        entity_count=len(entities),
        completed_entity_count=sum(
            entity.status == GenerationEntityStatus.COMPLETED
            for entity in entities
        ),
        failed_entity_count=sum(
            entity.status == GenerationEntityStatus.FAILED
            for entity in entities
        ),
    )

@router.get(
    "/{data_model_id}/generation/{job_id}/validation",
    response_model=GenerationValidationResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_validation(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationValidationResponse:
    """Return validation results for a generation job."""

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

    return GenerationValidationResponse(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        validation=(
            GenerationValidationSummary.model_validate(validation_data)
            if (validation_data := dependencies.generation_validation_store.get(
                data_model_id=data_model_id,
                job_id=job_id,
            )) is not None
            else None
        ),
    )

@router.get(
    "/{data_model_id}/generation/{job_id}/validation/summary",
    response_model=GenerationValidationSummaryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_validation_summary(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationValidationSummaryResponse:
    """Return only the metrics displayed in the Results validation summary."""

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

    validation = dependencies.generation_validation_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if validation is None:
        validation_data = {}
    elif isinstance(validation, dict):
        validation_data = validation
    elif hasattr(validation, "model_dump"):
        validation_data = validation.model_dump()
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unsupported validation result format.",
        )

    evidence = validation_data.get("evidence")
    if not isinstance(evidence, dict):
        evidence = {}

    foreign_keys = evidence.get("foreign_keys")
    if not isinstance(foreign_keys, dict):
        foreign_keys = {}

    constraints = evidence.get("constraints")
    if not isinstance(constraints, dict):
        constraints = {}

    warnings = validation_data.get("warnings")
    if not isinstance(warnings, list):
        warnings = []

    return GenerationValidationSummaryResponse(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        valid=validation_data.get("valid"),
        rows_validated=validation_data.get("generated_rows", 0),
        expected_rows=validation_data.get("expected_rows", 0),
        entities_checked=validation_data.get("entity_count", 0),
        relationships_checked=foreign_keys.get("relationships_checked", 0),
        constraints_checked=constraints.get("constraints_checked", 0),
        error_count=validation_data.get("error_count", 0),
        warning_count=len(warnings),
    )
