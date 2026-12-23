"""
Specification Domain Context

Author:
-------
Ranjoy Sen

Purpose:
--------
Own shared dependencies and canonical operations used by specification domain services.

Responsibilities:
-----------------
- Own the shared data-model repository, specification repository, activity service, and validation service.
- Provide canonical specification retrieval and candidate validation.
- Expose the same dependency instances to all focused domain services.
"""
from typing import Any

from app.interfaces.data_model_repository import DataModelRepository
from app.interfaces.specification_repository import SpecificationRepository
from app.repositories.json_data_model_repository import JsonDataModelRepository
from app.repositories.json_specification_repository import JsonSpecificationRepository
from app.services.activity.activity_service import ActivityService
from app.services.specification.validation.errors import SpecificationValidationError
from app.services.specification.validation.service import SpecificationValidationService


class SpecificationContext:
    """Hold the shared dependencies and canonical specification operations."""

    def __init__(
        self,
        data_model_repository: DataModelRepository | None = None,
        specification_repository: SpecificationRepository | None = None,
        activity_service: ActivityService | None = None,
        specification_validation_service: SpecificationValidationService | None = None,
    ) -> None:
        self.data_model_repository = (
            data_model_repository
            if data_model_repository is not None
            else JsonDataModelRepository()
        )
        self.specification_repository = (
            specification_repository
            if specification_repository is not None
            else JsonSpecificationRepository()
        )
        self.activity_service = (
            activity_service if activity_service is not None else ActivityService()
        )
        self.specification_validation_service = (
            specification_validation_service
            if specification_validation_service is not None
            else SpecificationValidationService()
        )

    def get_specification(self, data_model_id: str) -> dict[str, Any] | None:
        """Return the canonical specification for a Data Model."""
        data_model = self.data_model_repository.get_by_id_any(
            data_model_id=data_model_id,
        )
        if data_model is None:
            return None
        return self.specification_repository.get_or_create(
            data_model_id=data_model_id,
            model_name=data_model.name,
            model_description=data_model.description,
        )

    def validate_candidate_specification(self, candidate: dict[str, Any]) -> None:
        """Reject candidates that fail canonical validation."""
        result = self.specification_validation_service.validate(candidate)
        if not result.get("can_continue", False):
            raise SpecificationValidationError(result)


class SpecificationDomainService:
    """Expose shared context operations to focused specification services."""

    def __init__(self, context: SpecificationContext) -> None:
        self._context = context

    @property
    def _data_model_repository(self):
        return self._context.data_model_repository

    @property
    def _specification_repository(self):
        return self._context.specification_repository

    @property
    def _activity_service(self):
        return self._context.activity_service

    @property
    def _specification_validation_service(self):
        return self._context.specification_validation_service

    def get_specification(self, data_model_id: str) -> dict[str, Any] | None:
        return self._context.get_specification(data_model_id)

    def _validate_candidate_specification(self, candidate: dict[str, Any]) -> None:
        self._context.validate_candidate_specification(candidate)
