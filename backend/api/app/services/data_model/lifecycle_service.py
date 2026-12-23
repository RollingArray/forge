"""File: lifecycle_service.py

Data Model Lifecycle Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinate the creation, duplication, and deletion of FORGE data models.

Responsibilities:
-----------------
- Create data models and record creation activity.
- Duplicate canonical specifications and model metadata.
- Roll back failed specification duplication.
- Delete data models and record deletion activity.
- Preserve lifecycle activity failure-handling behavior.
"""

import logging
from copy import deepcopy

from app.constants.activity import ActivityType
from app.interfaces.data_model import DataModel
from app.interfaces.data_model_repository import DataModelRepository
from app.repositories.json_specification_repository import JsonSpecificationRepository
from app.services.activity.activity_service import ActivityService
from app.services.data_model.normalization import normalize_tags


logger = logging.getLogger(__name__)


class DataModelLifecycleService:
    def __init__(
        self,
        data_model_repository: DataModelRepository,
        activity_service: ActivityService,
        specification_repository: JsonSpecificationRepository,
    ) -> None:
        self._data_model_repository = data_model_repository
        self._activity_service = activity_service
        self._specification_repository = specification_repository

    def create_data_model(
        self,
        owner_user_id: str,
        name: str,
        description: str,
        color: str,
        tags: list[str],
    ) -> DataModel:
        """Create a new FORGE data model."""

        normalized_name = name.strip()
        normalized_description = description.strip()
        normalized_tags = normalize_tags(tags)

        if not normalized_name:
            normalized_name = "Untitled Data Model"

        data_model = self._data_model_repository.create(
            owner_user_id=owner_user_id,
            name=normalized_name,
            description=normalized_description,
            color=color,
            tags=normalized_tags,
        )

        self._activity_service.record(
            owner_user_id=owner_user_id,
            actor_user_id=owner_user_id,
            activity_type=ActivityType.DATA_MODEL_CREATED,
            title="Data Model created",
            description=f"Created Data Model '{data_model.name}'",
            data_model_id=data_model.data_model_id,
            metadata={
                "data_model_name": data_model.name,
            },
        )

        return data_model

    def duplicate_data_model(
        self,
        data_model_id: str,
        owner_user_id: str,
    ) -> DataModel | None:
        """Duplicate an owner's model and its canonical specification."""

        source = self._data_model_repository.get_by_id(
            data_model_id=data_model_id,
            owner_user_id=owner_user_id,
        )
        if source is None:
            return None

        source_specification = self._specification_repository.read(
            data_model_id
        )
        if source_specification is None:
            return None

        source_model = source_specification.get("model")
        if not isinstance(source_model, dict):
            raise ValueError(
                "The source specification has no valid model object."
            )

        # Preserve the complete original ID while keeping the card name
        # within the existing 120-character API limit.
        suffix = f" - {source.data_model_id}"
        prefix = "Copy of "
        available_name_length = 120 - len(prefix) - len(suffix)
        copied_source_name = source.name[:available_name_length].rstrip()
        duplicate_name = f"{prefix}{copied_source_name}{suffix}"

        copied_specification = deepcopy(source_specification)
        copied_specification["model"]["name"] = duplicate_name

        duplicate = self._data_model_repository.create(
            owner_user_id=owner_user_id,
            name=duplicate_name,
            description=source.description,
            color=source.color,
            tags=list(source.tags),
        )

        try:
            self._specification_repository.save(
                duplicate.data_model_id,
                copied_specification,
            )
        except Exception:
            # Roll back both sides of the new model. Repository cleanup
            # removes only the canonical specification and temporary file.
            try:
                self._specification_repository.delete(
                    duplicate.data_model_id
                )
            finally:
                self._data_model_repository.delete(
                    data_model_id=duplicate.data_model_id,
                    owner_user_id=owner_user_id,
                )
            raise

        try:
            self._activity_service.record(
                owner_user_id=owner_user_id,
                actor_user_id=owner_user_id,
                activity_type=ActivityType.DATA_MODEL_DUPLICATED,
                title="Data Model duplicated",
                description=(
                    f"Duplicated Data Model '{source.name}' "
                    f"as '{duplicate.name}'"
                ),
                data_model_id=duplicate.data_model_id,
                metadata={
                    "data_model_name": duplicate.name,
                    "source_data_model_id": source.data_model_id,
                    "source_data_model_name": source.name,
                },
            )
        except Exception:
            # The model and specification are already safely persisted.
            # Activity history must not make a successful copy appear failed.
            logger.exception(
                "Failed to record duplication activity for Data Model %s",
                duplicate.data_model_id,
            )

        return duplicate

    def delete_data_model(
        self,
        data_model_id: str,
        owner_user_id: str,
    ) -> bool:
        """Delete a FORGE data model owned by the specified user."""

        data_model = self._data_model_repository.get_by_id(
            data_model_id=data_model_id,
            owner_user_id=owner_user_id,
        )

        deleted = self._data_model_repository.delete(
            data_model_id=data_model_id,
            owner_user_id=owner_user_id,
        )

        if deleted:
            data_model_name = (
                data_model.name
                if data_model is not None
                else data_model_id
            )

            self._activity_service.record(
                owner_user_id=owner_user_id,
                actor_user_id=owner_user_id,
                activity_type=ActivityType.DATA_MODEL_DELETED,
                title="Data Model deleted",
                description=f"Deleted Data Model '{data_model_name}'",
                data_model_id=data_model_id,
                metadata={
                    "data_model_name": data_model_name,
                },
            )

        return deleted
