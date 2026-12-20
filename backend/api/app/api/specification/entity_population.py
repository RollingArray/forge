"""
entity_population.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Organize FORGE specification API functionality.

Responsibilities:
-----------------
- Handle 2 specification API endpoint(s).
- Preserve existing request, response, and validation behavior.
- Delegate shared operations to common specification services.
"""
from fastapi import APIRouter
from fastapi import Depends, HTTPException, status
from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.specification_entity_model import UpdateEntityPopulationRequest, UpdateEntityPopulationScalingRequest
from app.api.specification.dependencies import data_model_access_service, specification_service

router = APIRouter()

@router.put(
    "/{data_model_id}/specification/entities/{entity_name}/population/scaling",
    status_code=status.HTTP_200_OK,
)
async def update_entity_population_scaling(
    data_model_id: str,
    entity_name: str,
    request: UpdateEntityPopulationScalingRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Update the population scaling of an existing FORGE entity."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        entity = specification_service.update_entity_population_scaling(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            entity_name=entity_name,
            scaling=request.scaling.value,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return entity

@router.put(
    "/{data_model_id}/specification/entities/{entity_name}/population",
    status_code=status.HTTP_200_OK,
)
async def update_entity_population(
    data_model_id: str,
    entity_name: str,
    request: UpdateEntityPopulationRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Update the population of an existing FORGE entity."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        entity = specification_service.update_entity_population(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            entity_name=entity_name,
            count=request.count,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return entity
