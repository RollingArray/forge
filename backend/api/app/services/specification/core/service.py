"""
Specification Service Facade

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the stable public facade for FORGE specification business operations.

Responsibilities:
-----------------
- Preserve the established SpecificationService constructor and public API.
- Compose focused domain services over one shared SpecificationContext.
- Delegate entity, field, population, relationship, foreign-key, and constraint operations.
- Preserve canonical specification retrieval, persistence, and validation entry points.
"""

from __future__ import annotations
from copy import deepcopy
from typing import Any

from app.interfaces.data_model_repository import DataModelRepository
from app.interfaces.specification_repository import SpecificationRepository
from app.services.activity.activity_service import ActivityService
from app.models.specification_entity_model import (
    CreateEntityRequest,
    UpdateEntityRequest,
)
from app.models.specification_field_model import (
    CreateFieldRequest,
    UpdateFieldRequest,
)
from app.models.specification_constraint_model import (
    CreateConstraintRequest,
    UpdateConstraintRequest,
)
from app.models.specification_relationship_model import (
    CreateRelationshipRequest,
)
from app.models.specification_foreign_key_model import (
    CreateForeignKeyRequest,
    ExistingForeignKeyRequest,
    UpdateForeignKeyRequest,
)
from app.constants.activity import ActivityType
from app.services.specification.validation.service import SpecificationValidationService
from app.services.specification.validation.errors import SpecificationValidationError
from app.services.specification.defaults.service import apply_specification_defaults
from app.services.shared.relationships.endpoint import parse_relationship_endpoint
from app.repositories.json_data_model_repository import JsonDataModelRepository
from app.repositories.json_specification_repository import JsonSpecificationRepository
from app.services.specification.core.context import SpecificationContext
from app.services.specification.core.entities import EntityService
from app.services.specification.core.entity_lifecycle import EntityLifecycleService
from app.services.specification.core.fields import FieldService
from app.services.specification.core.field_deletion import FieldDeletionService
from app.services.specification.core.population import PopulationService
from app.services.specification.core.population_plan import PopulationPlanService
from app.services.specification.core.foreign_keys import ForeignKeyService
from app.services.specification.core.foreign_key_updates import ForeignKeyUpdateService
from app.services.specification.core.relationships import RelationshipService
from app.services.specification.core.relationship_updates import RelationshipUpdateService
from app.services.specification.core.constraints import ConstraintService
from app.services.specification.core.constraint_deletion import ConstraintDeletionService
from app.services.specification.mixins.core_entities import EntityFacadeMixin
from app.services.specification.mixins.core_fields import FieldFacadeMixin
from app.services.specification.mixins.core_population import PopulationFacadeMixin
from app.services.specification.mixins.core_foreign_keys import ForeignKeyFacadeMixin
from app.services.specification.mixins.core_relationships import RelationshipFacadeMixin
from app.services.specification.mixins.core_constraints import ConstraintFacadeMixin
from app.services.specification.core.helpers.relationship_helpers import (
    _build_foreign_key_name,
    _relationship_endpoints_for_foreign_key,
    _relationship_uses_foreign_key,
)


class SpecificationService(
    EntityFacadeMixin,
    FieldFacadeMixin,
    PopulationFacadeMixin,
    ForeignKeyFacadeMixin,
    RelationshipFacadeMixin,
    ConstraintFacadeMixin,
):
    """Provide the stable public interface for specification operations."""

    def __init__(
        self,
        data_model_repository: DataModelRepository | None = None,
        specification_repository: SpecificationRepository | None = None,
        activity_service: ActivityService | None = None,
        specification_validation_service: SpecificationValidationService | None = None,
    ) -> None:
        self._context = SpecificationContext(
            data_model_repository=(
                data_model_repository
                if data_model_repository is not None
                else JsonDataModelRepository()
            ),
            specification_repository=(
                specification_repository
                if specification_repository is not None
                else JsonSpecificationRepository()
            ),
            activity_service=(
                activity_service if activity_service is not None else ActivityService()
            ),
            specification_validation_service=(
                specification_validation_service
                if specification_validation_service is not None
                else SpecificationValidationService()
            ),
        )
        # Preserve the original internal dependency attributes for compatibility.
        self._data_model_repository = self._context.data_model_repository
        self._specification_repository = self._context.specification_repository
        self._activity_service = self._context.activity_service
        self._specification_validation_service = self._context.specification_validation_service

        self._entities = EntityService(self._context)
        self._entity_lifecycle = EntityLifecycleService(self._context)
        self._fields = FieldService(self._context)
        self._field_deletion = FieldDeletionService(self._context)
        self._population = PopulationService(self._context)
        self._population_plan = PopulationPlanService(self._context)
        self._foreign_keys = ForeignKeyService(self._context)
        self._foreign_key_updates = ForeignKeyUpdateService(self._context)
        self._relationships = RelationshipService(self._context)
        self._relationship_updates = RelationshipUpdateService(self._context)
        self._constraints = ConstraintService(self._context)
        self._constraint_deletion = ConstraintDeletionService(self._context)

    @property
    def _data_model_repository(self) -> DataModelRepository:
        return self._context.data_model_repository

    @_data_model_repository.setter
    def _data_model_repository(self, value: DataModelRepository) -> None:
        self._context.data_model_repository = value

    @property
    def _specification_repository(self) -> SpecificationRepository:
        return self._context.specification_repository

    @_specification_repository.setter
    def _specification_repository(self, value: SpecificationRepository) -> None:
        self._context.specification_repository = value

    @property
    def _activity_service(self) -> ActivityService:
        return self._context.activity_service

    @_activity_service.setter
    def _activity_service(self, value: ActivityService) -> None:
        self._context.activity_service = value

    @property
    def _specification_validation_service(self) -> SpecificationValidationService:
        return self._context.specification_validation_service

    @_specification_validation_service.setter
    def _specification_validation_service(self, value: SpecificationValidationService) -> None:
        self._context.specification_validation_service = value

    def get_specification(
        self,
        data_model_id: str,
    ) -> dict[str, Any] | None:
        """Return the canonical specification for a Data Model."""

        data_model = self._data_model_repository.get_by_id_any(
            data_model_id=data_model_id,
        )

        if data_model is None:
            return None

        return self._specification_repository.get_or_create(
            data_model_id=data_model_id,
            model_name=data_model.name,
            model_description=data_model.description,
        )

    def save_specification(
        self,
        data_model_id: str,
        specification: dict[str, Any],
        *,
        default_assumptions: list[str] | None = None,
    ) -> dict[str, Any] | None:
        """Persist a canonical specification after applying deterministic defaults."""
        with self._specification_repository.transaction(data_model_id):

            if self.get_specification(data_model_id=data_model_id) is None:
                return None

            candidate, applied_assumptions = apply_specification_defaults(
                specification,
            )

            if default_assumptions is not None:
                default_assumptions.extend(applied_assumptions)

            return self._specification_repository.save(
                data_model_id=data_model_id,
                specification=candidate,
            )

    def _validate_candidate_specification(self, candidate: dict[str, Any]) -> None:
        self._context.validate_candidate_specification(candidate)
