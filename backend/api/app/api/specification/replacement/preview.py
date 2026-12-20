"""
preview.py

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
from app.models.specification_import_model import SpecificationReplacementPreviewRequest
from app.api.specification.dependencies import data_model_access_service, data_model_repository, specification_csv_replacement_service, specification_import_repository
from app.api.specification.replacement.helpers import _replacement_csv_digest, _replacement_summary

router = APIRouter()

@router.post(
    "/{data_model_id}/specification/replacement/preview",
    status_code=status.HTTP_200_OK,
)
async def specification_replacement_preview(
    data_model_id: str,
    request: SpecificationReplacementPreviewRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Validate a complete replacement without writing the specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    data_model = data_model_repository.get_by_id_any(
        data_model_id=data_model_id,
    )
    if data_model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    existing = specification_import_repository.read(data_model_id)
    baseline = (
        existing
        if existing is not None
        else specification_import_repository._create_empty_specification(
            model_name=data_model.name,
            model_description=data_model.description,
        )
    )

    csv_sections = request.csv.model_dump()
    converted = specification_csv_replacement_service.convert(
        csv_sections=csv_sections,
        existing_specification=baseline,
    )
    csv_digest = _replacement_csv_digest(csv_sections)
    base_revision = specification_import_repository.revision(baseline)

    if converted["issues"]:
        return {
            "base_revision": base_revision,
            "csv_digest": csv_digest,
            "can_apply": False,
            "summary": {
                "entities": 0,
                "fields_and_keys": 0,
                "foreign_keys": 0,
                "relationships": 0,
                "constraints": 0,
            },
            "validation": None,
            "issues": converted["issues"],
            "candidate": None,
        }

    candidate = converted["specification"]

    return {
        "base_revision": base_revision,
        "csv_digest": csv_digest,
        "can_apply": True,
        "summary": _replacement_summary(candidate),
        "validation": None,
        "issues": [],
        "candidate": candidate,
    }
