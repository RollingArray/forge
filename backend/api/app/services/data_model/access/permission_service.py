"""File: permission_service.py

Data Model Permission Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Evaluate ownership and permissions for FORGE data models.

Responsibilities:
-----------------
- Resolve data model ownership.
- Evaluate role-based permissions.
- Expose operation-specific permission checks.
- Resolve effective user roles.
"""

from app.constants.data_model_permissions import (
    DATA_MODEL_ROLE_PERMISSIONS,
    DataModelPermission,
)
from app.interfaces.data_model_access_repository import DataModelAccessRepository
from app.interfaces.data_model_repository import DataModelRepository


class DataModelPermissionService:
    def __init__(
        self,
        data_model_repository: DataModelRepository,
        access_repository: DataModelAccessRepository,
    ) -> None:
        self._data_model_repository = data_model_repository
        self._access_repository = access_repository

    def is_owner(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether the specified user owns the data model."""

        data_model = self._data_model_repository.get_by_id(
            data_model_id=data_model_id,
            owner_user_id=user_id,
        )

        return data_model is not None

    def has_permission(
        self,
        data_model_id: str,
        user_id: str,
        permission: DataModelPermission,
    ) -> bool:
        """Return whether a user has the specified permission."""

        if self.is_owner(
            data_model_id=data_model_id,
            user_id=user_id,
        ):
            return True

        access = self._access_repository.get_access(
            data_model_id=data_model_id,
            user_id=user_id,
        )

        if access is None:
            return False

        return permission in DATA_MODEL_ROLE_PERMISSIONS.get(
            access.role,
            frozenset(),
        )

    def can_view(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can view the data model."""

        return self.has_permission(
            data_model_id=data_model_id,
            user_id=user_id,
            permission=DataModelPermission.VIEW,
        )

    def can_edit(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can edit the data model."""

        return self.has_permission(
            data_model_id=data_model_id,
            user_id=user_id,
            permission=DataModelPermission.EDIT,
        )

    def can_validate(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can validate the data model."""

        return self.has_permission(
            data_model_id=data_model_id,
            user_id=user_id,
            permission=DataModelPermission.VALIDATE,
        )

    def can_generate(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can generate data."""

        return self.has_permission(
            data_model_id=data_model_id,
            user_id=user_id,
            permission=DataModelPermission.GENERATE,
        )

    def can_view_results(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can view generation results."""

        return self.has_permission(
            data_model_id=data_model_id,
            user_id=user_id,
            permission=DataModelPermission.VIEW_RESULTS,
        )

    def can_export(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can export generated data."""

        return self.has_permission(
            data_model_id=data_model_id,
            user_id=user_id,
            permission=DataModelPermission.EXPORT,
        )

    def can_share(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can share the data model."""

        return self.is_owner(
            data_model_id=data_model_id,
            user_id=user_id,
        )

    def can_manage_access(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can manage model access."""

        return self.is_owner(
            data_model_id=data_model_id,
            user_id=user_id,
        )

    def can_delete(
        self,
        data_model_id: str,
        user_id: str,
    ) -> bool:
        """Return whether a user can delete the data model."""

        return self.is_owner(
            data_model_id=data_model_id,
            user_id=user_id,
        )

    def get_role(
        self,
        data_model_id: str,
        user_id: str,
    ) -> str | None:
        """Return the effective role for a user."""

        if self.is_owner(
            data_model_id=data_model_id,
            user_id=user_id,
        ):
            return "OWNER"

        access = self._access_repository.get_access(
            data_model_id=data_model_id,
            user_id=user_id,
        )

        if access is None:
            return None

        return access.role.value
