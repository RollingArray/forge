"""
validation.py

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
from app.models.specification_import_model import SpecificationReplacementValidationRequest
from app.repositories.json_specification_repository import SpecificationRevisionConflict
from app.api.specification.dependencies import data_model_access_service, data_model_repository, specification_csv_replacement_service, specification_import_repository, specification_validation_service
from app.api.specification.replacement.helpers import _replacement_csv_digest, _replacement_summary

router = APIRouter()

@router.post(
    "/{data_model_id}/specification/replacement/validate",
    status_code=status.HTTP_200_OK,
)
async def specification_replacement_validate(
    data_model_id: str,
    request: SpecificationReplacementValidationRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Validate a converted replacement using the canonical validator."""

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

    csv_sections = request.csv.model_dump()

    if _replacement_csv_digest(csv_sections) != request.csv_digest:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The CSV content differs from the prepared replacement.",
        )

    try:
        with specification_import_repository.transaction(data_model_id):
            existing = specification_import_repository.read(data_model_id)
            baseline = (
                existing
                if existing is not None
                else specification_import_repository._create_empty_specification(
                    model_name=data_model.name,
                    model_description=data_model.description,
                )
            )

            current_revision = specification_import_repository.revision(baseline)
            if current_revision != request.base_revision:
                raise SpecificationRevisionConflict(
                    "The specification changed after preparation. "
                    "Return to the Wizard and prepare the replacement again."
                )

            converted = specification_csv_replacement_service.convert(
                csv_sections=csv_sections,
                existing_specification=baseline,
            )

            if converted["issues"]:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail={
                        "message": "The replacement CSV contains conversion errors.",
                        "issues": converted["issues"],
                    },
                )

            candidate = converted["specification"]

            # Reuse the exact validation service used by Model Validation.
            validation = specification_validation_service.validate(
                candidate,
                allow_unmapped_relationship_warnings=True,
            )

            return {
                "base_revision": current_revision,
                "csv_digest": request.csv_digest,
                "summary": _replacement_summary(candidate),
                "validation": validation,
                "specification": candidate,
            }

    except SpecificationRevisionConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
