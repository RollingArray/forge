"""
apply.py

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
from app.models.specification_import_model import SpecificationReplacementApplyRequest
from app.constants.activity import ActivityType
from app.repositories.json_specification_repository import SpecificationRevisionConflict
from app.api.specification.dependencies import activity_service, data_model_access_service, data_model_repository, logger, specification_csv_replacement_service, specification_import_repository, specification_validation_service
from app.api.specification.replacement.helpers import _replacement_csv_digest, _replacement_summary

router = APIRouter()

@router.post(
    "/{data_model_id}/specification/replacement/apply",
    status_code=status.HTTP_200_OK,
)
async def specification_replacement_apply(
    data_model_id: str,
    request: SpecificationReplacementApplyRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Apply the reviewed CSV replacement against the exact specification revision."""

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
    actual_digest = _replacement_csv_digest(csv_sections)

    if actual_digest != request.csv_digest:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The CSV content differs from the reviewed preview.",
        )

    try:
        # The repository lock serializes the complete read, revision check,
        # conversion, validation, and conditional write.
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

            current_revision = specification_import_repository.revision(
                baseline
            )
            if current_revision != request.base_revision:
                raise SpecificationRevisionConflict(
                    "The specification changed after preview. "
                    "Refresh the preview before applying the replacement."
                )

            converted = specification_csv_replacement_service.convert(
                csv_sections=csv_sections,
                existing_specification=baseline,
            )
            if converted["issues"]:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail={
                        "message": "The replacement CSV contains errors.",
                        "issues": converted["issues"],
                    },
                )

            candidate = converted["specification"]

            # Enforce the same Model Validation rules again while holding
            # the repository transaction. Invalid candidates are never saved.
            validation = specification_validation_service.validate(
                candidate,
                allow_unmapped_relationship_warnings=True,
            )

            if not validation.get("can_continue", False):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail={
                        "message": (
                            "The replacement specification failed Model Validation."
                        ),
                        "validation": validation,
                    },
                )

            saved = specification_import_repository.save_if_revision(
                data_model_id=data_model_id,
                expected_revision=request.base_revision,
                specification=candidate,
                missing_specification=(
                    baseline if existing is None else None
                ),
            )
            resulting_revision = specification_import_repository.revision(
                saved
            )

    except SpecificationRevisionConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    summary = _replacement_summary(saved)

    try:
        activity_service.record(
            owner_user_id=data_model.owner_user_id,
            actor_user_id=user.user_id,
            activity_type=ActivityType.SPECIFICATION_IMPORT_APPLIED,
            title="Specification replaced",
            description=(
                "The Specification Wizard replaced the five CSV-managed "
                "specification sections."
            ),
            data_model_id=data_model_id,
            metadata={
                "operation": "replace_specification_sections",
                "source": "specification_wizard",
                "format": "csv",
                "outcome": "success",
                "base_revision": request.base_revision,
                "resulting_revision": resulting_revision,
                "csv_digest": request.csv_digest,
                **summary,
            },
        )
    except Exception:
        # The specification is already committed. A secondary activity
        # failure must not make the client believe the replacement failed.
        logger.exception(
            "Specification replacement committed but activity recording "
            "failed for data model %s.",
            data_model_id,
        )

    return {
        "applied": True,
        "summary": summary,
        "specification_revision": resulting_revision,
    }
