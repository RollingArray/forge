"""File: collaboration_service.py

Data Model Collaboration Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Manage collaboration access for FORGE data models.

Responsibilities:
-----------------
- Grant and update user access.
- Retrieve model access records.
- Revoke user access.
- Enforce permission-service authorization.
- Record collaboration activity.
"""

from app.constants.activity import ActivityType
from app.constants.data_model_access import DataModelAccessRole
from app.interfaces.data_model_access import DataModelAccess
from app.interfaces.data_model_access_repository import DataModelAccessRepository
from app.services.activity.activity_service import ActivityService
from app.services.data_model.access.permission_service import (
    DataModelPermissionService,
)


class DataModelCollaborationService:
    def __init__(
        self,
        access_repository: DataModelAccessRepository,
        activity_service: ActivityService,
        permission_service: DataModelPermissionService,
    ) -> None:
        self._access_repository = access_repository
        self._activity_service = activity_service
        self._permission_service = permission_service

    def grant_access(
        self,
        data_model_id: str,
        owner_user_id: str,
        target_user_id: str,
        role: DataModelAccessRole,
    ) -> DataModelAccess | None:
        """Grant or update access for an existing FORGE user."""

        if not self._permission_service.can_manage_access(
            data_model_id=data_model_id,
            user_id=owner_user_id,
        ):
            return None

        existing_access = self._access_repository.get_access(
            data_model_id=data_model_id,
            user_id=target_user_id,
        )

        access = self._access_repository.grant_access(
            data_model_id=data_model_id,
            user_id=target_user_id,
            role=role,
        )

        if access is None:
            return None

        if existing_access is None:
            self._activity_service.record(
                owner_user_id=owner_user_id,
                actor_user_id=owner_user_id,
                activity_type=ActivityType.DATA_MODEL_ACCESS_GRANTED,
                title="Data Model access granted",
                description=(
                    f"Granted {role.value.title()} access to user "
                    f"'{target_user_id}'"
                ),
                data_model_id=data_model_id,
                metadata={
                    "target_user_id": target_user_id,
                    "role": role.value,
                },
            )
        elif existing_access.role != role:
            self._activity_service.record(
                owner_user_id=owner_user_id,
                actor_user_id=owner_user_id,
                activity_type=ActivityType.DATA_MODEL_ACCESS_ROLE_CHANGED,
                title="Data Model access role changed",
                description=(
                    f"Changed user '{target_user_id}' access from "
                    f"{existing_access.role.value.title()} to "
                    f"{role.value.title()}"
                ),
                data_model_id=data_model_id,
                metadata={
                    "target_user_id": target_user_id,
                    "from_role": existing_access.role.value,
                    "to_role": role.value,
                },
            )

        return access

    def update_role(
        self,
        data_model_id: str,
        owner_user_id: str,
        target_user_id: str,
        role: DataModelAccessRole,
    ) -> DataModelAccess | None:
        """Update an existing user's access role when called by the owner."""

        if not self._permission_service.can_manage_access(
            data_model_id=data_model_id,
            user_id=owner_user_id,
        ):
            return None

        if target_user_id == owner_user_id:
            return None

        existing_access = self._access_repository.get_access(
            data_model_id=data_model_id,
            user_id=target_user_id,
        )

        if existing_access is None or existing_access.role == role:
            return None

        access = self._access_repository.update_role(
            data_model_id=data_model_id,
            user_id=target_user_id,
            role=role,
        )

        if access is None:
            return None

        self._activity_service.record(
            owner_user_id=owner_user_id,
            actor_user_id=owner_user_id,
            activity_type=ActivityType.DATA_MODEL_ACCESS_ROLE_CHANGED,
            title="Data Model access role changed",
            description=(
                f"Changed user '{target_user_id}' access from "
                f"{existing_access.role.value.title()} to "
                f"{role.value.title()}"
            ),
            data_model_id=data_model_id,
            metadata={
                "target_user_id": target_user_id,
                "from_role": existing_access.role.value,
                "to_role": role.value,
            },
        )

        return access

    def get_access(
        self,
        data_model_id: str,
        user_id: str,
    ) -> list[DataModelAccess] | None:
        """Return access records when the user can view the data model."""

        if not self._permission_service.can_view(
            data_model_id=data_model_id,
            user_id=user_id,
        ):
            return None

        return self._access_repository.get_by_data_model_id(
            data_model_id=data_model_id,
        )

    def revoke_access(
        self,
        data_model_id: str,
        owner_user_id: str,
        target_user_id: str,
    ) -> bool:
        """Revoke an existing user's access when called by the owner."""

        if not self._permission_service.can_manage_access(
            data_model_id=data_model_id,
            user_id=owner_user_id,
        ):
            return False

        if target_user_id == owner_user_id:
            return False

        existing_access = self._access_repository.get_access(
            data_model_id=data_model_id,
            user_id=target_user_id,
        )

        if existing_access is None:
            return False

        revoked = self._access_repository.revoke_access(
            data_model_id=data_model_id,
            user_id=target_user_id,
        )

        if revoked:
            self._activity_service.record(
                owner_user_id=owner_user_id,
                actor_user_id=owner_user_id,
                activity_type=ActivityType.DATA_MODEL_ACCESS_REVOKED,
                title="Data Model access revoked",
                description=(
                    f"Revoked user '{target_user_id}' access"
                ),
                data_model_id=data_model_id,
                metadata={
                    "target_user_id": target_user_id,
                    "role": existing_access.role.value,
                },
            )

        return revoked
