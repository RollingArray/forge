"""
entities.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Organize FORGE specification API functionality.

Responsibilities:
-----------------
- Handle 4 specification API endpoint(s).
- Preserve existing request, response, and validation behavior.
- Delegate shared operations to common specification services.
"""
from fastapi import APIRouter
from fastapi import Depends, HTTPException, status
from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.specification_entity_model import CreateEntityRequest, UpdateEntityRequest, UpdateEntityIdentityRequest
from app.api.specification.dependencies import data_model_access_service, specification_service

router = APIRouter()

@router.post(
    "/{data_model_id}/specification/entities",
    status_code=status.HTTP_201_CREATED,
)
async def create_entity(
    data_model_id: str,
    request: CreateEntityRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Create an entity in the canonical FORGE specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        entity = specification_service.create_entity(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            request=request,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return entity

@router.put(
    "/{data_model_id}/specification/entities/{entity_name}",
    status_code=status.HTTP_200_OK,
)
async def update_entity(
    data_model_id: str,
    entity_name: str,
    request: UpdateEntityRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Update the editable details of an existing FORGE entity."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        entity = specification_service.update_entity(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            entity_name=entity_name,
            request=request,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return entity

@router.put(
    "/{data_model_id}/specification/entities/{entity_name}/identity",
    status_code=status.HTTP_200_OK,
)
async def update_entity_identity(
    data_model_id: str,
    entity_name: str,
    request: UpdateEntityIdentityRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Define the identity fields for an existing FORGE entity."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        entity = specification_service.update_entity_identity(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            entity_name=entity_name,
            fields=request.fields,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return entity

@router.delete(
    "/{data_model_id}/specification/entities/{entity_name}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_entity(
    data_model_id: str,
    entity_name: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> None:
    """Delete an entity from the canonical FORGE specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        deleted = specification_service.delete_entity(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            entity_name=entity_name,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entity not found.",
        )
