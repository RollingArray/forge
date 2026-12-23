"""File: test_data_model_access_service.py

Data Model Access Service Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verify data model permission and collaboration service behavior.

Responsibilities:
-----------------
- Verify ownership and role-based permissions.
- Verify authorization of collaboration operations.
- Verify access grants, role changes, and revocations.
- Verify collaboration activity recording.
- Verify protection of owner access.
"""

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.constants.activity import ActivityType
from app.constants.data_model_access import DataModelAccessRole
from app.constants.data_model_permissions import (
    DATA_MODEL_ROLE_PERMISSIONS,
    DataModelPermission,
)
from app.interfaces.data_model_access import DataModelAccess
from app.services.data_model.data_model_access_service import (
    DataModelAccessService,
)


OWNER_ID = "owner-1"
OTHER_OWNER_ID = "owner-2"
MODEL_ID = "model-1"
CONTRIBUTOR_ID = "contributor-1"
VIEWER_ID = "viewer-1"
UNKNOWN_ID = "unknown-user"


class InMemoryDataModelRepository:
    def __init__(self):
        self.owners = {
            MODEL_ID: OWNER_ID,
            "model-2": OTHER_OWNER_ID,
        }

    def get_by_id(self, data_model_id, owner_user_id):
        if self.owners.get(data_model_id) != owner_user_id:
            return None

        return SimpleNamespace(
            data_model_id=data_model_id,
            owner_user_id=owner_user_id,
        )


class InMemoryAccessRepository:
    def __init__(self):
        self.records = {}

    def grant_access(self, data_model_id, user_id, role):
        access = DataModelAccess(
            data_model_id=data_model_id,
            user_id=user_id,
            role=role,
            granted_at=datetime.now(timezone.utc),
        )
        self.records[(data_model_id, user_id)] = access
        return access

    def get_access(self, data_model_id, user_id):
        return self.records.get((data_model_id, user_id))

    def get_by_data_model_id(self, data_model_id):
        return [
            access
            for (model_id, _), access in self.records.items()
            if model_id == data_model_id
        ]

    def get_by_user_id(self, user_id):
        return [
            access
            for (_, target_user_id), access in self.records.items()
            if target_user_id == user_id
        ]

    def update_role(self, data_model_id, user_id, role):
        existing = self.get_access(data_model_id, user_id)
        if existing is None:
            return None

        updated = DataModelAccess(
            data_model_id=data_model_id,
            user_id=user_id,
            role=role,
            granted_at=existing.granted_at,
        )
        self.records[(data_model_id, user_id)] = updated
        return updated

    def revoke_access(self, data_model_id, user_id):
        key = (data_model_id, user_id)
        if key not in self.records:
            return False

        del self.records[key]
        return True


class RecordingActivityService:
    def __init__(self):
        self.events = []

    def record(self, **kwargs):
        self.events.append(kwargs)
        return SimpleNamespace(**kwargs)


@pytest.fixture
def access_context():
    data_model_repository = InMemoryDataModelRepository()
    access_repository = InMemoryAccessRepository()
    activity_service = RecordingActivityService()

    access_repository.grant_access(
        MODEL_ID,
        CONTRIBUTOR_ID,
        DataModelAccessRole.CONTRIBUTOR,
    )
    access_repository.grant_access(
        MODEL_ID,
        VIEWER_ID,
        DataModelAccessRole.VIEWER,
    )

    service = DataModelAccessService(
        data_model_repository=data_model_repository,
        access_repository=access_repository,
        activity_service=activity_service,
    )

    return SimpleNamespace(
        service=service,
        data_model_repository=data_model_repository,
        access_repository=access_repository,
        activity_service=activity_service,
    )


@pytest.mark.parametrize(
    "permission",
    list(DataModelPermission),
)
def test_owner_has_every_permission(access_context, permission):
    assert access_context.service.has_permission(
        MODEL_ID,
        OWNER_ID,
        permission,
    ) is True


@pytest.mark.parametrize(
    "role",
    list(DataModelAccessRole),
)
@pytest.mark.parametrize(
    "permission",
    list(DataModelPermission),
)
def test_shared_user_permissions_follow_role_matrix(
    access_context,
    role,
    permission,
):
    user_id = (
        CONTRIBUTOR_ID
        if role == DataModelAccessRole.CONTRIBUTOR
        else VIEWER_ID
    )

    expected = permission in DATA_MODEL_ROLE_PERMISSIONS[role]

    assert access_context.service.has_permission(
        MODEL_ID,
        user_id,
        permission,
    ) is expected


def test_unknown_user_has_no_permissions(access_context):
    for permission in DataModelPermission:
        assert access_context.service.has_permission(
            MODEL_ID,
            UNKNOWN_ID,
            permission,
        ) is False


def test_owner_and_effective_role_resolution(access_context):
    service = access_context.service

    assert service.is_owner(MODEL_ID, OWNER_ID) is True
    assert service.is_owner(MODEL_ID, UNKNOWN_ID) is False
    assert service.get_role(MODEL_ID, OWNER_ID) == "OWNER"
    assert service.get_role(MODEL_ID, CONTRIBUTOR_ID) == "CONTRIBUTOR"
    assert service.get_role(MODEL_ID, VIEWER_ID) == "VIEWER"
    assert service.get_role(MODEL_ID, UNKNOWN_ID) is None


def test_owner_only_permissions_are_not_granted_to_contributors_or_viewers(
    access_context,
):
    service = access_context.service

    owner_only = (
        DataModelPermission.SHARE,
        DataModelPermission.MANAGE_ACCESS,
        DataModelPermission.DELETE,
    )

    for permission in owner_only:
        assert service.has_permission(
            MODEL_ID,
            CONTRIBUTOR_ID,
            permission,
        ) is False
        assert service.has_permission(
            MODEL_ID,
            VIEWER_ID,
            permission,
        ) is False


def test_unauthorized_user_cannot_grant_update_or_revoke_access(
    access_context,
):
    service = access_context.service

    assert service.grant_access(
        MODEL_ID,
        CONTRIBUTOR_ID,
        "new-user",
        DataModelAccessRole.VIEWER,
    ) is None

    assert service.update_role(
        MODEL_ID,
        CONTRIBUTOR_ID,
        VIEWER_ID,
        DataModelAccessRole.CONTRIBUTOR,
    ) is None

    assert service.revoke_access(
        MODEL_ID,
        CONTRIBUTOR_ID,
        VIEWER_ID,
    ) is False

    assert access_context.activity_service.events == []
    assert access_context.access_repository.get_access(
        MODEL_ID,
        "new-user",
    ) is None


def test_owner_can_grant_access_and_records_grant_activity(access_context):
    service = access_context.service

    access = service.grant_access(
        MODEL_ID,
        OWNER_ID,
        "new-user",
        DataModelAccessRole.CONTRIBUTOR,
    )

    assert access is not None
    assert access.role == DataModelAccessRole.CONTRIBUTOR

    events = access_context.activity_service.events
    assert len(events) == 1
    assert events[0]["activity_type"] == ActivityType.DATA_MODEL_ACCESS_GRANTED
    assert events[0]["owner_user_id"] == OWNER_ID
    assert events[0]["actor_user_id"] == OWNER_ID
    assert events[0]["data_model_id"] == MODEL_ID
    assert events[0]["metadata"] == {
        "target_user_id": "new-user",
        "role": "CONTRIBUTOR",
    }


def test_regranting_with_new_role_records_role_change(access_context):
    service = access_context.service

    updated = service.grant_access(
        MODEL_ID,
        OWNER_ID,
        CONTRIBUTOR_ID,
        DataModelAccessRole.VIEWER,
    )

    assert updated is not None
    assert updated.role == DataModelAccessRole.VIEWER

    events = access_context.activity_service.events
    assert len(events) == 1
    assert (
        events[0]["activity_type"]
        == ActivityType.DATA_MODEL_ACCESS_ROLE_CHANGED
    )
    assert events[0]["metadata"] == {
        "target_user_id": CONTRIBUTOR_ID,
        "from_role": "CONTRIBUTOR",
        "to_role": "VIEWER",
    }


def test_regranting_same_role_does_not_record_activity(access_context):
    access_context.service.grant_access(
        MODEL_ID,
        OWNER_ID,
        CONTRIBUTOR_ID,
        DataModelAccessRole.CONTRIBUTOR,
    )

    assert access_context.activity_service.events == []


def test_owner_can_update_role_and_records_activity(access_context):
    updated = access_context.service.update_role(
        MODEL_ID,
        OWNER_ID,
        CONTRIBUTOR_ID,
        DataModelAccessRole.VIEWER,
    )

    assert updated is not None
    assert updated.role == DataModelAccessRole.VIEWER

    events = access_context.activity_service.events
    assert len(events) == 1
    assert (
        events[0]["activity_type"]
        == ActivityType.DATA_MODEL_ACCESS_ROLE_CHANGED
    )
    assert events[0]["metadata"]["from_role"] == "CONTRIBUTOR"
    assert events[0]["metadata"]["to_role"] == "VIEWER"


def test_update_role_returns_none_for_missing_or_unchanged_access(
    access_context,
):
    service = access_context.service

    assert service.update_role(
        MODEL_ID,
        OWNER_ID,
        UNKNOWN_ID,
        DataModelAccessRole.VIEWER,
    ) is None

    assert service.update_role(
        MODEL_ID,
        OWNER_ID,
        CONTRIBUTOR_ID,
        DataModelAccessRole.CONTRIBUTOR,
    ) is None

    assert access_context.activity_service.events == []


def test_viewer_can_retrieve_access_records(access_context):
    records = access_context.service.get_access(
        MODEL_ID,
        VIEWER_ID,
    )

    assert records is not None
    assert {record.user_id for record in records} == {
        CONTRIBUTOR_ID,
        VIEWER_ID,
    }


def test_user_without_view_permission_cannot_retrieve_access(
    access_context,
):
    records = access_context.service.get_access(
        MODEL_ID,
        UNKNOWN_ID,
    )

    assert records is None


def test_owner_can_revoke_access_and_records_activity(access_context):
    revoked = access_context.service.revoke_access(
        MODEL_ID,
        OWNER_ID,
        CONTRIBUTOR_ID,
    )

    assert revoked is True
    assert access_context.access_repository.get_access(
        MODEL_ID,
        CONTRIBUTOR_ID,
    ) is None

    events = access_context.activity_service.events
    assert len(events) == 1
    assert events[0]["activity_type"] == ActivityType.DATA_MODEL_ACCESS_REVOKED
    assert events[0]["metadata"] == {
        "target_user_id": CONTRIBUTOR_ID,
        "role": "CONTRIBUTOR",
    }


def test_owner_cannot_change_or_revoke_own_access(access_context):
    service = access_context.service

    assert service.update_role(
        MODEL_ID,
        OWNER_ID,
        OWNER_ID,
        DataModelAccessRole.VIEWER,
    ) is None

    assert service.revoke_access(
        MODEL_ID,
        OWNER_ID,
        OWNER_ID,
    ) is False

    assert access_context.activity_service.events == []


def test_owner_cannot_revoke_missing_access(access_context):
    assert access_context.service.revoke_access(
        MODEL_ID,
        OWNER_ID,
        UNKNOWN_ID,
    ) is False

    assert access_context.activity_service.events == []


def test_facade_delegates_to_both_collaborators(access_context):
    service = access_context.service

    assert service._permission_service is not None
    assert service._collaboration_service is not None

    assert service.can_view(MODEL_ID, VIEWER_ID) is True
    assert service.can_edit(MODEL_ID, VIEWER_ID) is False

    access = service.grant_access(
        MODEL_ID,
        OWNER_ID,
        "facade-user",
        DataModelAccessRole.VIEWER,
    )

    assert access is not None
    assert service.get_role(MODEL_ID, "facade-user") == "VIEWER"
