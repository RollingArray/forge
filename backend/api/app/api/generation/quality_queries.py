"""
File: quality_queries.py
Title: Generation Quality Query API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose measured quality dimensions and summary metrics.

Responsibilities:
-----------------
- Retrieve quality dimensions for generation jobs.
- Return the six quality metrics used by the Results view.
- Enforce generation access and job ownership.
- Preserve existing quality response contracts.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.generation_model import (
    GenerationQualityDimensions,
    GenerationQualityResponse,
    GenerationQualityMetricSummary,
    GenerationQualitySummaryResponse,
)

from . import dependencies


router = APIRouter(tags=["Generation"])


@router.get(
    "/{data_model_id}/generation/{job_id}/quality",
    response_model=GenerationQualityResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_quality(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationQualityResponse:
    """Return measured quality dimensions for a generation job."""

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

    quality_data = dependencies.generation_quality_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
    )
    quality = (
        GenerationQualityDimensions.model_validate(quality_data)
        if quality_data is not None
        else None
    )

    return GenerationQualityResponse(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        quality=quality,
    )

@router.get(
    "/{data_model_id}/generation/{job_id}/quality/summary",
    response_model=GenerationQualitySummaryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_quality_summary(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationQualitySummaryResponse:
    """Return only the six metrics displayed in the Results quality summary."""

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

    def metric(
        dimension: dict | None,
        value_key: str,
    ) -> GenerationQualityMetricSummary:
        """Extract a summary value without exposing detailed dimension data."""

        if not isinstance(dimension, dict):
            return GenerationQualityMetricSummary(
                value=None,
                measurement_status="UNAVAILABLE",
            )

        value = dimension.get(value_key)
        explicit_status = dimension.get("measurement_status")

        if explicit_status:
            measurement_status = str(explicit_status)
        elif dimension.get("available") is False or value is None:
            measurement_status = "UNAVAILABLE"
        else:
            measurement_status = "AVAILABLE"

        return GenerationQualityMetricSummary(
            value=value,
            measurement_status=measurement_status,
        )

    quality = dependencies.generation_quality_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    def dimension(name: str) -> dict | None:
        if quality is None:
            return None

        if isinstance(quality, dict):
            value = quality.get(name)
        else:
            value = getattr(quality, name, None)

        return value if isinstance(value, dict) else None

    return GenerationQualitySummaryResponse(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        population_fidelity=metric(
            dimension("population_fidelity"),
            "fidelity_rate",
        ),
        relationship_count=metric(
            dimension("relationship_fidelity"),
            "relationships_analyzed",
        ),
        distribution_count=metric(
            dimension("distribution_fidelity"),
            "fields_analyzed",
        ),
        statistical_count=metric(
            dimension("statistical_fidelity"),
            "numeric_fields_analyzed",
        ),
        throughput=metric(
            dimension("performance"),
            "rows_per_second",
        ),
        identity_count=metric(
            dimension("identity_space_utilization"),
            "entities_analyzed",
        ),
    )
