"""
File: Data Model Service

Data Model Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinate application-level operations for FORGE data models.

Responsibilities:
-----------------
- Create, retrieve, update, and manage data models.
- Coordinate data model repository operations.
- Integrate data model access and authorization.
- Coordinate specification associations.
- Record relevant data model activity.
"""


from app.interfaces.data_model import DataModel
from app.interfaces.data_model_access_repository import DataModelAccessRepository
from app.interfaces.data_model_repository import DataModelRepository
from app.repositories.json_data_model_repository import (
    JsonDataModelRepository,
)
from app.repositories.json_data_model_access_repository import JsonDataModelAccessRepository
from app.services.activity.activity_service import ActivityService
from app.services.data_model.data_model_access_service import DataModelAccessService
from app.repositories.json_specification_repository import JsonSpecificationRepository
from app.services.data_model.lifecycle_service import DataModelLifecycleService
from app.services.data_model.update_service import DataModelUpdateService
from app.services.data_model.query_service import DataModelQueryService



class DataModelService:
    """Coordinate FORGE data model operations."""

    def __init__(
        self,
        data_model_repository: DataModelRepository | None = None,
        data_model_access_repository: DataModelAccessRepository | None = None,
        activity_service: ActivityService | None = None,
        data_model_access_service: DataModelAccessService | None = None,
        specification_repository: JsonSpecificationRepository | None = None,
    ) -> None:
        self._data_model_repository = (
            data_model_repository
            if data_model_repository is not None
            else JsonDataModelRepository()
        )
        self._data_model_access_repository = (
            data_model_access_repository
            if data_model_access_repository is not None
            else JsonDataModelAccessRepository()
        )
        self._activity_service = (
            activity_service
            if activity_service is not None
            else ActivityService()
        )
        self._data_model_access_service = (
            data_model_access_service
            if data_model_access_service is not None
            else DataModelAccessService(
                data_model_repository=self._data_model_repository,
                access_repository=self._data_model_access_repository,
                activity_service=self._activity_service,
            )
        )
        self._specification_repository = (
            specification_repository
            if specification_repository is not None
            else JsonSpecificationRepository()
        )
        self._lifecycle_service = DataModelLifecycleService(
            data_model_repository=self._data_model_repository,
            activity_service=self._activity_service,
            specification_repository=self._specification_repository,
        )
        self._query_service = DataModelQueryService(
            data_model_repository=self._data_model_repository,
            data_model_access_repository=self._data_model_access_repository,
            specification_repository=self._specification_repository,
        )
        self._update_service = DataModelUpdateService(
            data_model_repository=self._data_model_repository,
            activity_service=self._activity_service,
            data_model_access_service=self._data_model_access_service,
        )


    def create_data_model(
        self,
        owner_user_id: str,
        name: str,
        description: str,
        color: str,
        tags: list[str],
    ) -> DataModel:
        return self._lifecycle_service.create_data_model(
            owner_user_id=owner_user_id,
            name=name,
            description=description,
            color=color,
            tags=tags,
        )


    def duplicate_data_model(
        self,
        data_model_id: str,
        owner_user_id: str,
    ) -> DataModel | None:
        return self._lifecycle_service.duplicate_data_model(
            data_model_id=data_model_id,
            owner_user_id=owner_user_id,
        )


    def update_data_model(
        self,
        data_model_id: str,
        actor_user_id: str,
        name: str,
        description: str,
        color: str,
        tags: list[str],
    ) -> DataModel | None:
        return self._update_service.update_data_model(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            name=name,
            description=description,
            color=color,
            tags=tags,
        )


    def delete_data_model(
        self,
        data_model_id: str,
        owner_user_id: str,
    ) -> bool:
        return self._lifecycle_service.delete_data_model(
            data_model_id=data_model_id,
            owner_user_id=owner_user_id,
        )


    def get_data_models(
        self,
        owner_user_id: str,
    ) -> list[DataModel]:
        return self._query_service.get_data_models(
            owner_user_id=owner_user_id,
        )


    def get_data_model_counts(
        self,
        data_model: DataModel,
    ) -> tuple[int, int]:
        return self._query_service.get_data_model_counts(
            data_model=data_model,
        )
