"""
specification.py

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
from typing import Literal
from fastapi import Depends, HTTPException, status
from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.specification_model import SpecificationModel
from app.constants.activity import ActivityType
from app.api.specification.dependencies import activity_service, data_model_access_service, data_model_repository, specification_import_repository, specification_service, specification_validation_service

router = APIRouter()

@router.get(
    "/{data_model_id}/specification",
    response_model=SpecificationModel,
    status_code=status.HTTP_200_OK,
)
async def get_specification(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> SpecificationModel:
    """Return the canonical FORGE specification for a visible Data Model."""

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
            detail="Data model not found.",
        )

    return SpecificationModel(**specification)

@router.put(
    "/{data_model_id}/specification",
    response_model=SpecificationModel,
    status_code=status.HTTP_200_OK,
)
async def save_specification(
    data_model_id: str,
    request: SpecificationModel,
    source: Literal["manual", "ai"] = "manual",
    user: AuthUser = Depends(get_authenticated_user),
) -> SpecificationModel:
    """Validate and persist a reviewed canonical specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    candidate = request.model_dump(mode="python")

    # Semantic validation is available separately. Persist structurally valid
    # specifications so users can correct semantic findings in Model Studio.
    default_assumptions: list[str] = []
    saved = specification_service.save_specification(
        data_model_id=data_model_id,
        specification=candidate,
        default_assumptions=default_assumptions,
    )

    if saved is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    data_model = data_model_repository.get_by_id_any(
        data_model_id=data_model_id,
    )
    if data_model is not None:
        entities = saved.get("entities", [])
        fields_count = sum(
            len(entity.get("fields", []))
            for entity in entities
            if isinstance(entity, dict)
            and isinstance(entity.get("fields", []), list)
        )
        activity_service.record(
            owner_user_id=data_model.owner_user_id,
            actor_user_id=user.user_id,
            activity_type=ActivityType.SPECIFICATION_SAVED,
            title="Specification saved",
            description="A specification was validated and saved.",
            data_model_id=data_model_id,
            metadata={
                "source": source,
                "operation": (
                    "save_and_open_model_studio"
                    if source == "ai"
                    else "save_specification"
                ),
                "outcome": "success",
                "default_assumptions": default_assumptions,
                "specification_revision": (
                    specification_import_repository.revision(saved)
                ),
                "entities": len(entities),
                "fields": fields_count,
                "relationships": len(saved.get("relationships", [])),
                "foreign_keys": len(saved.get("foreign_keys", [])),
                "constraints": len(saved.get("constraints", [])),
            },
        )

    return SpecificationModel(**saved)

@router.get(
    "/{data_model_id}/specification/validation",
    status_code=status.HTTP_200_OK,
)
async def validate_specification(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Validate the canonical FORGE specification for a visible Data Model."""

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
            detail="Data model not found.",
        )

    result = specification_validation_service.validate(specification)
    data_model = data_model_repository.get_by_id_any(
        data_model_id=data_model_id,
    )
    if data_model is not None:
        findings = result.get("findings", [])
        failed = not result.get("can_continue", False)
        activity_service.record(
            owner_user_id=data_model.owner_user_id,
            actor_user_id=user.user_id,
            activity_type=(
                ActivityType.MODEL_VALIDATION_FAILED
                if failed
                else ActivityType.MODEL_VALIDATED
            ),
            title=(
                "Specification validation failed"
                if failed
                else "Specification validated"
            ),
            description=(
                f"Validation completed with {len(findings)} finding(s)."
            ),
            data_model_id=data_model_id,
            metadata={
                "outcome": "failed" if failed else "success",
                "specification_revision": (
                    specification_import_repository.revision(specification)
                ),
                "can_continue": result.get("can_continue", False),
                "errors": result.get("errors", 0),
                "warnings": result.get("warnings", 0),
                "passed": result.get("passed", 0),
                "total_checks": result.get("total_checks", len(findings)),
                "entities_validated": result.get("entities_validated", 0),
            },
        )
    return result
