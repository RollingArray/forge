"""
population.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Organize FORGE specification API functionality.

Responsibilities:
-----------------
- Handle 3 specification API endpoint(s).
- Preserve existing request, response, and validation behavior.
- Delegate shared operations to common specification services.
"""
from fastapi import APIRouter
from fastapi import Depends, HTTPException, status
from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.population_model import AcceptPopulationPlanRequest, PopulationTargetRequest
from app.api.specification.dependencies import _require_valid_specification_for_progression, data_model_access_service, population_service, specification_service

router = APIRouter()

@router.get(
    "/{data_model_id}/population-plan",
    status_code=status.HTTP_200_OK,
)
async def get_population_plan(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Return the population plan for a visible Data Model."""

    if not data_model_access_service.can_view(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    _require_valid_specification_for_progression(data_model_id)

    population_plan = population_service.get_population_plan(
        data_model_id=data_model_id,
    )

    if population_plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return population_plan

@router.post(
    "/{data_model_id}/population-plan/candidate",
    status_code=status.HTTP_200_OK,
)
async def build_population_candidate(
    data_model_id: str,
    request: PopulationTargetRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Build and evaluate a target-driven candidate population plan."""

    if not data_model_access_service.can_view(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    _require_valid_specification_for_progression(data_model_id)

    candidate = population_service.build_candidate_plan(
        data_model_id=data_model_id,
        target=request.target,
        driver=request.driver,
    )

    if candidate is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return candidate

@router.post(
    "/{data_model_id}/population-plan/accept",
    status_code=status.HTTP_200_OK,
)
async def accept_population_plan(
    data_model_id: str,
    request: AcceptPopulationPlanRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Accept and persist the population plan for generation."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    _require_valid_specification_for_progression(data_model_id)

    try:
        specification = specification_service.accept_population_plan(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            populations=request.populations,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if specification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return specification
