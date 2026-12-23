"""File: query_service.py

Data Model Query Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Retrieve data models and their specification counts.

Responsibilities:
-----------------
- Retrieve owned data models.
- Retrieve models shared with a user.
- Deduplicate and sort accessible models.
- Read entity and relationship counts from specifications.
"""

from app.interfaces.data_model import DataModel
from app.interfaces.data_model_access_repository import DataModelAccessRepository
from app.interfaces.data_model_repository import DataModelRepository
from app.repositories.json_specification_repository import JsonSpecificationRepository


class DataModelQueryService:
    def __init__(
        self,
        data_model_repository: DataModelRepository,
        data_model_access_repository: DataModelAccessRepository,
        specification_repository: JsonSpecificationRepository,
    ) -> None:
        self._data_model_repository = data_model_repository
        self._data_model_access_repository = data_model_access_repository
        self._specification_repository = specification_repository

    def get_data_models(
        self,
        owner_user_id: str,
    ) -> list[DataModel]:
        """Return data models owned by or shared with the specified user."""

        owned_models = self._data_model_repository.get_by_owner_user_id(
            owner_user_id=owner_user_id,
        )

        access_records = self._data_model_access_repository.get_by_user_id(
            user_id=owner_user_id,
        )

        shared_models: list[DataModel] = []

        for access in access_records:
            data_model = self._data_model_repository.get_by_id_any(
                data_model_id=access.data_model_id,
            )

            if data_model is not None:
                shared_models.append(data_model)

        data_models_by_id = {
            data_model.data_model_id: data_model
            for data_model in owned_models
        }

        for data_model in shared_models:
            data_models_by_id[data_model.data_model_id] = data_model

        return sorted(
            data_models_by_id.values(),
            key=lambda data_model: data_model.updated_at,
            reverse=True,
        )


    def get_data_model_counts(
        self,
        data_model: DataModel,
    ) -> tuple[int, int]:
        """Return entity and relationship counts from the canonical specification."""

        specification = self._specification_repository.get_or_create(
            data_model_id=data_model.data_model_id,
            model_name=data_model.name,
            model_description=data_model.description,
        )

        entities = specification.get("entities", [])
        relationships = specification.get("relationships", [])

        return (
            len(entities) if isinstance(entities, list) else 0,
            len(relationships) if isinstance(relationships, list) else 0,
        )
