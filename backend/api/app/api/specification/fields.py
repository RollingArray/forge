"""
fields.py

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
from app.models.specification_field_model import CreateFieldRequest, UpdateFieldRequest
from app.services.specification.validation.errors import SpecificationValidationError
from app.api.specification.dependencies import data_model_access_service, specification_service

router = APIRouter()

@router.post(
    "/{data_model_id}/specification/entities/{entity_name}/fields",
    status_code=status.HTTP_201_CREATED,
)
async def create_field(
    data_model_id: str,
    entity_name: str,
    request: CreateFieldRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Create a field in an existing FORGE entity."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        field = specification_service.create_field(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            entity_name=entity_name,
            request=request,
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

    if field is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return field

@router.put(
    "/{data_model_id}/specification/entities/{entity_name}/fields/{field_name:path}",
    status_code=status.HTTP_200_OK,
)
async def update_field(
    data_model_id: str,
    entity_name: str,
    field_name: str,
    request: UpdateFieldRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Update an existing field in a FORGE entity."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        field = specification_service.update_field(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            entity_name=entity_name,
            field_name=field_name,
            request=request,
        )
    except SpecificationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=exc.result,
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    if field is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return field

@router.delete(
    "/{data_model_id}/specification/entities/{entity_name}/fields/{field_name:path}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_field(
    data_model_id: str,
    entity_name: str,
    field_name: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> None:
    """Delete a field that has no remaining specification dependencies."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        field = specification_service.delete_field(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            entity_name=entity_name,
            field_name=field_name,
        )
    except ValueError as exc:
        detail = str(exc)
        code = (
            status.HTTP_409_CONFLICT
            if detail.startswith("Cannot delete field")
            else status.HTTP_404_NOT_FOUND
        )
        raise HTTPException(status_code=code, detail=detail) from exc

    if field is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )
