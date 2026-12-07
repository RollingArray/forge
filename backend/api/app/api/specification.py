"""
File: specification.py
Purpose: FORGE model specification API endpoints.

Author: Ranjoy Sen
Email: ranjoy.sen@collins.com
"""

import hashlib
import logging
import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.population_model import (
    AcceptPopulationPlanRequest,
    PopulationTargetRequest,
)
from app.models.specification_entity_model import (
    CreateEntityRequest,
    UpdateEntityRequest,
    UpdateEntityIdentityRequest,
    UpdateEntityPopulationRequest,
    UpdateEntityPopulationScalingRequest,
)
from app.models.specification_field_model import (
    CreateFieldRequest,
    UpdateFieldRequest,
)
from app.models.specification_constraint_model import (
    CreateConstraintRequest,
    UpdateConstraintRequest,
    DeleteConstraintRequest,
)
from app.models.specification_relationship_model import (
    CreateRelationshipRequest,
    DeleteRelationshipRequest,
    UpdateRelationshipRequest,
)
from app.models.specification_foreign_key_model import (
    CreateForeignKeyRequest,
    ExistingForeignKeyRequest,
    UpdateForeignKeyRequest,
)
from app.models.specification_model import SpecificationModel
from app.models.specification_import_model import (
    SpecificationImportPreviewRequest,
    SpecificationImportPreviewResponse,
    SpecificationImportApplyRequest,
    SpecificationImportApplyResponse,
    SpecificationReplacementPreviewRequest,
    SpecificationReplacementValidationRequest,
    SpecificationReplacementApplyRequest,
)
from app.services.data_model_access_service import DataModelAccessService
from app.services.activity_service import ActivityService
from app.constants.activity import ActivityType
from app.repositories.json_data_model_repository import JsonDataModelRepository
from app.repositories.json_specification_repository import (
    JsonSpecificationRepository,
    SpecificationRevisionConflict,
)
from app.services.population_service import PopulationService
from app.services.specification_service import SpecificationService
from app.services.specification_validation_service import SpecificationValidationService
from app.services.specification_import_service import SpecificationImportService
from app.services.specification_csv_replacement_service import (
    SpecificationCsvReplacementService,
)
from app.services.specification_csv_export_service import (
    SpecificationCsvExportService,
)
from app.services.specification_validation_error import SpecificationValidationError


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/data-models",
    tags=["Specifications"],
)

population_service = PopulationService()
specification_service = SpecificationService()
specification_validation_service = SpecificationValidationService()
data_model_access_service = DataModelAccessService()
activity_service = ActivityService()
data_model_repository = JsonDataModelRepository()
specification_import_service = SpecificationImportService()
specification_csv_replacement_service = (
    SpecificationCsvReplacementService()
)
specification_csv_export_service = SpecificationCsvExportService()
specification_import_repository = JsonSpecificationRepository()


def _require_valid_specification_for_progression(
    data_model_id: str,
) -> dict:
    """Block population progression when canonical validation fails."""

    specification = specification_service.get_specification(
        data_model_id=data_model_id,
    )
    if specification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    result = specification_validation_service.validate(specification)
    if not result.get("can_continue", False):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result,
        )

    return specification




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
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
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
    "/{data_model_id}/specification/entities/{entity_name}/fields/{field_name}",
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
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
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
    "/{data_model_id}/specification/entities/{entity_name}/fields/{field_name}",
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


@router.post(
    "/{data_model_id}/specification/foreign-keys",
    status_code=status.HTTP_201_CREATED,
)
async def create_foreign_key(
    data_model_id: str,
    request: CreateForeignKeyRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Create a deterministic foreign key in the canonical FORGE specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        foreign_key = specification_service.create_foreign_key(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            request=request,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if foreign_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return foreign_key


@router.put(
    "/{data_model_id}/specification/foreign-keys",
)
async def update_foreign_key(
    data_model_id: str,
    request: UpdateForeignKeyRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Update a deterministic foreign key in the canonical FORGE specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        foreign_key = specification_service.update_foreign_key(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            request=request,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if foreign_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return foreign_key


@router.delete(
    "/{data_model_id}/specification/foreign-keys",
)
async def delete_foreign_key(
    data_model_id: str,
    request: ExistingForeignKeyRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Delete a deterministic foreign key from the canonical FORGE specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        foreign_key = specification_service.delete_foreign_key(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            request=request,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if foreign_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return foreign_key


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
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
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



@router.post(
    "/{data_model_id}/specification/constraints",
    status_code=status.HTTP_201_CREATED,
)
async def create_constraint(
    data_model_id: str,
    request: CreateConstraintRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Create a deterministic constraint in a FORGE specification."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        constraint = specification_service.create_constraint(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            request=request,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if constraint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return constraint


@router.put(
    "/{data_model_id}/specification/constraints",
    status_code=status.HTTP_200_OK,
)
async def update_constraint(
    data_model_id: str,
    request: UpdateConstraintRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> dict:
    """Update a deterministic constraint."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        constraint = specification_service.update_constraint(
            data_model_id=data_model_id,
            actor_user_id=user.user_id,
            request=request,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if constraint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return constraint


@router.delete(
    "/{data_model_id}/specification/constraints",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_constraint(
    data_model_id: str,
    request: DeleteConstraintRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> None:
    """Delete a deterministic constraint."""

    if not data_model_access_service.can_edit(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    deleted = specification_service.delete_constraint(
        data_model_id=data_model_id,
        actor_user_id=user.user_id,
        request=request.model_dump(),
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Constraint not found.",
        )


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
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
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


@router.post(
    "/{data_model_id}/specification/import/preview",
    response_model=SpecificationImportPreviewResponse,
    status_code=status.HTTP_200_OK,
)
async def specification_import_preview(
    data_model_id: str,
    request: SpecificationImportPreviewRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> SpecificationImportPreviewResponse:
    """Preview additive CSV changes without modifying the specification."""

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
    parsed = specification_import_service.parse_and_convert(csv_sections)

    existing = specification_import_repository.read(data_model_id)
    baseline = (
        existing
        if existing is not None
        else specification_import_repository._create_empty_specification(
            model_name=data_model.name,
            model_description=data_model.description,
        )
    )

    merged = specification_import_service.merge_into_specification(
        existing_specification=baseline,
        parsed_result=parsed,
    )

    canonical_csv = json.dumps(
        csv_sections,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    csv_digest = hashlib.sha256(canonical_csv).hexdigest()

    return SpecificationImportPreviewResponse(
        base_revision=specification_import_repository.revision(baseline),
        csv_digest=csv_digest,
        can_apply=merged["can_apply"],
        summary=merged["summary"],
        sections=parsed["sections"],
        additions=merged["additions"],
        already_present=merged["already_present"],
        conflicts=merged["conflicts"],
        issues=merged["issues"],
    )


@router.post(
    "/{data_model_id}/specification/import/apply",
    response_model=SpecificationImportApplyResponse,
    status_code=status.HTTP_200_OK,
)
async def specification_import_apply(
    data_model_id: str,
    request: SpecificationImportApplyRequest,
    user: AuthUser = Depends(get_authenticated_user),
) -> SpecificationImportApplyResponse:
    """Apply the exact reviewed CSV against the reviewed specification revision."""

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
    canonical_csv = json.dumps(
        csv_sections,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    actual_digest = hashlib.sha256(canonical_csv).hexdigest()

    if actual_digest != request.csv_digest:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The CSV content differs from the reviewed preview.",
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

            current_revision = specification_import_repository.revision(
                baseline
            )
            if current_revision != request.base_revision:
                raise SpecificationRevisionConflict(
                    "The specification changed after preview. "
                    "Refresh the preview before applying the import."
                )

            parsed = specification_import_service.parse_and_convert(
                csv_sections
            )
            merged = specification_import_service.merge_into_specification(
                existing_specification=baseline,
                parsed_result=parsed,
            )

            if not merged["can_apply"]:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "message": "The CSV import contains conflicts or validation issues.",
                        "summary": merged["summary"],
                        "conflicts": merged["conflicts"],
                        "issues": merged["issues"],
                    },
                )

            if merged["additions"]:
                saved = specification_import_repository.save_if_revision(
                    data_model_id=data_model_id,
                    expected_revision=request.base_revision,
                    specification=merged["candidate"],
                    missing_specification=(
                        baseline if existing is None else None
                    ),
                )
            else:
                saved = baseline

            resulting_revision = specification_import_repository.revision(
                saved
            )

    except SpecificationRevisionConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if merged["additions"]:
        section_counts = {
            section: sum(
                1 for item in merged["additions"]
                if item["section"] == section
            )
            for section in (
                "entities",
                "fields_and_keys",
                "relationships",
                "foreign_keys",
                "constraints",
            )
        }

        activity_metadata = {
            **merged["summary"],
            "operation": "apply_additions_and_open_model_studio",
            "source": "specification_wizard",
            "format": "csv",
            "outcome": "success",
            "entities_added": section_counts["entities"],
            "fields_added": section_counts["fields_and_keys"],
            "relationships_added": section_counts["relationships"],
            "foreign_keys_added": section_counts["foreign_keys"],
            "constraints_added": section_counts["constraints"],
            "base_revision": request.base_revision,
            "resulting_revision": resulting_revision,
            "csv_digest": request.csv_digest,
        }

        activity_service.record(
            owner_user_id=data_model.owner_user_id,
            actor_user_id=user.user_id,
            activity_type=ActivityType.SPECIFICATION_IMPORT_APPLIED,
            title="Specification imported",
            description=(
                f"CSV import added {len(merged['additions'])} "
                "specification definitions."
            ),
            data_model_id=data_model_id,
            metadata=activity_metadata,
        )

    return SpecificationImportApplyResponse(
        applied=True,
        summary=merged["summary"],
        specification_revision=resulting_revision,
    )


def _replacement_csv_digest(csv_sections: dict[str, str]) -> str:
    """Hash the exact normalized CSV request payload."""
    canonical_csv = json.dumps(
        csv_sections,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical_csv).hexdigest()


def _replacement_summary(specification: dict) -> dict[str, int]:
    """Return counts for the five complete replacement sections."""
    entities = specification.get("entities", [])
    return {
        "entities": len(entities),
        "fields_and_keys": sum(
            len(entity.get("fields", []))
            for entity in entities
            if isinstance(entity, dict)
            and isinstance(entity.get("fields", []), list)
        ),
        "foreign_keys": len(specification.get("foreign_keys", [])),
        "relationships": len(specification.get("relationships", [])),
        "constraints": len(specification.get("constraints", [])),
    }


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
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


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
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "message": "The replacement CSV contains conversion errors.",
                        "issues": converted["issues"],
                    },
                )

            candidate = converted["specification"]

            # Reuse the exact validation service used by Model Validation.
            validation = specification_validation_service.validate(candidate)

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
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "message": "The replacement CSV contains errors.",
                        "issues": converted["issues"],
                    },
                )

            candidate = converted["specification"]

            # Enforce the same Model Validation rules again while holding
            # the repository transaction. Invalid candidates are never saved.
            validation = specification_validation_service.validate(candidate)

            if not validation.get("can_continue", False):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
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
