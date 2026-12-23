"""
relationships.py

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
from app.models.specification_relationship_model import CreateRelationshipRequest, DeleteRelationshipRequest, UpdateRelationshipRequest
from app.services.specification.validation.errors import SpecificationValidationError
from app.api.specification.dependencies import data_model_access_service, specification_service

router = APIRouter()

@router.post(
    "/{data_model_id}/specification/relationships",
    status_code=status.HTTP_201_CREATED,
)
async def create_relationship(
    data_model_id: str,
    request: CreateRelationshipRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Create a relationship in the canonical FORGE specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        relationship = specification_service.create_relationship(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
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

    if relationship is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return relationship

@router.put(
    "/{data_model_id}/specification/relationships",
    status_code=status.HTTP_200_OK,
)
async def update_relationship(
    data_model_id: str,
    request: UpdateRelationshipRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Update an existing relationship in the canonical FORGE specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        relationship = specification_service.update_relationship(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            existing_relationship=request.existing.model_dump(),
            request=request.relationship,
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

    if relationship is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return relationship

@router.delete(
    "/{data_model_id}/specification/relationships",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_relationship(
    data_model_id: str,
    request: DeleteRelationshipRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> None:
    """Delete a relationship from the canonical FORGE specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    relationship = request.model_dump()

    try:
        deleted = specification_service.delete_relationship(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            relationship=relationship,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Relationship not found.",
        )
