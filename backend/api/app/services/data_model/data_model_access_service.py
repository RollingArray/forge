"""File: data_model_access_service.py

Data Model Access Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the public facade for data model access operations.

Responsibilities:
-----------------
- Preserve the public access service interface.
- Coordinate permission evaluation.
- Coordinate collaboration administration.
- Share repository and activity dependencies.
"""

from app.constants.data_model_access import DataModelAccessRole
from app.constants.data_model_permissions import DataModelPermission
from app.interfaces.data_model_access import DataModelAccess
from app.interfaces.data_model_access_repository import DataModelAccessRepository
from app.interfaces.data_model_repository import DataModelRepository
from app.repositories.json_data_model_access_repository import (
    JsonDataModelAccessRepository,
)
from app.repositories.json_data_model_repository import JsonDataModelRepository
from app.services.activity.activity_service import ActivityService
from app.services.data_model.access.collaboration_service import (
    DataModelCollaborationService,
)
from app.services.data_model.access.permission_service import (
    DataModelPermissionService,
)


class DataModelAccessService:
    """Determine user permissions and manage collaboration access."""

    def __init__(
        self,
        data_model_repository: DataModelRepository | None = None,
        access_repository: DataModelAccessRepository | None = None,
        activity_service: ActivityService | None = None,
    ) -> None:
        self._data_model_repository = (
            data_model_repository
            if data_model_repository is not None
            else JsonDataModelRepository()
        )
        self._access_repository = (
            access_repository
            if access_repository is not None
            else JsonDataModelAccessRepository()
        )
        self._activity_service = (
            activity_service
            if activity_service is not None
            else ActivityService()
        )

        self._permission_service = DataModelPermissionService(
            data_model_repository=self._data_model_repository,
            access_repository=self._access_repository,
        )
        self._collaboration_service = DataModelCollaborationService(
            access_repository=self._access_repository,
            activity_service=self._activity_service,
            permission_service=self._permission_service,
        )

    def is_owner(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether the specified user owns the data model."""

        return self._permission_service.is_owner(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def has_permission(
        self,
        data_model_id: str,
        user_id: str,
        permission: DataModelPermission,
    ) -> bool:
        """Return whether a user has the specified permission."""

        return self._permission_service.has_permission(
            data_model_id=data_model_id,
            user_id=user_id,
            permission=permission,
        )


    def can_view(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can view the data model."""

        return self._permission_service.can_view(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def can_edit(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can edit the data model."""

        return self._permission_service.can_edit(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def can_validate(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can validate the data model."""

        return self._permission_service.can_validate(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def can_generate(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can generate data."""

        return self._permission_service.can_generate(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def can_view_results(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can view generation results."""

        return self._permission_service.can_view_results(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def can_export(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can export generated data."""

        return self._permission_service.can_export(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def can_share(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can share the data model."""

        return self._permission_service.can_share(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def can_manage_access(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can manage model access."""

        return self._permission_service.can_manage_access(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def can_delete(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can delete the data model."""

        return self._permission_service.can_delete(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def get_role(
        self,
        data_model_id: str,
        user_id: str,
    ) -> str | None:
        """Return the effective role for a user."""

        return self._permission_service.get_role(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def grant_access(
        self,
        data_model_id: str,
        owner_user_id: str,
        target_user_id: str,
        role: DataModelAccessRole,
    ) -> DataModelAccess | None:
        """Grant or update access for an existing FORGE user."""

        return self._collaboration_service.grant_access(
            data_model_id=data_model_id,
            owner_user_id=owner_user_id,
            target_user_id=target_user_id,
            role=role,
        )


    def update_role(
        self,
        data_model_id: str,
        owner_user_id: str,
        target_user_id: str,
        role: DataModelAccessRole,
    ) -> DataModelAccess | None:
        """Update an existing user's access role when called by the owner."""

        return self._collaboration_service.update_role(
            data_model_id=data_model_id,
            owner_user_id=owner_user_id,
            target_user_id=target_user_id,
            role=role,
        )


    def get_access(
        self,
        data_model_id: str,
        user_id: str,
    ) -> list[DataModelAccess] | None:
        """Return access records when the user can view the data model."""

        return self._collaboration_service.get_access(
            data_model_id=data_model_id,
            user_id=user_id,
        )


    def revoke_access(
        self,
        data_model_id: str,
        owner_user_id: str,
        target_user_id: str,
    ) -> bool:
        """Revoke an existing user's access when called by the owner."""

        return self._collaboration_service.revoke_access(
            data_model_id=data_model_id,
            owner_user_id=owner_user_id,
            target_user_id=target_user_id,
        )
