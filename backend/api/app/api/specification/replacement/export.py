"""
export.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Organize FORGE specification API functionality.

Responsibilities:
-----------------
- Handle 1 specification API endpoint(s).
- Preserve existing request, response, and validation behavior.
- Delegate shared operations to common specification services.
"""
from fastapi import APIRouter
from fastapi import Depends, HTTPException, status
from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.api.specification.dependencies import data_model_access_service, specification_csv_export_service, specification_service

router = APIRouter()

@router.get(
    "/{data_model_id}/specification/replacement/export",
    status_code=status.HTTP_200_OK,
)
async def specification_replacement_export(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict[str, str]:
    """Export the five editable specification sections as CSV."""

    if not data_model_access_service.can_view(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    specification = specification_service.get_specification(
        data_model_id=data_model_id,
    )

    if specification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Specification not found.",
        )

    try:
        return specification_csv_export_service.export(specification)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
