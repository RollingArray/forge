"""
File: activity_service.py

activity_service.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Aggregate and present activity visible within a FORGE workspace.

Responsibilities:
-----------------
- Collect workspace-level and data-model activity events.
- Resolve owned and shared data-model visibility.
- Merge, sort, and paginate activity records.
- Resolve actor, target, and data-model display names.
- Build human-readable descriptions for activity types.
"""

from app.constants.activity import ACTIVITY_PRESENTATION, ActivityType
from app.interfaces.activity import Activity
from app.services.workspace.activity_description import build_activity_description
from app.interfaces.data_model_repository import DataModelRepository
from app.interfaces.data_model_access_repository import DataModelAccessRepository
from app.interfaces.user_repository import UserRepository
from app.interfaces.workspace_activity import WorkspaceActivity
from app.services.activity.activity_service import ActivityService as ActivityEventService


class WorkspaceActivityService:
    def __init__(
        self,
        data_model_repository: DataModelRepository,
        data_model_access_repository: DataModelAccessRepository,
        activity_service: ActivityEventService,
        user_repository: UserRepository,
    ) -> None:
        self._data_model_repository = data_model_repository
        self._data_model_access_repository = data_model_access_repository
        self._activity_service = activity_service
        self._user_repository = user_repository

    def get_activity_page(
        self,
        owner_user_id: str,
        offset: int = 0,
        limit: int = 25,
    ) -> tuple[list[WorkspaceActivity], bool]:
        """Return a page of visible workspace activity and whether more exists."""

        if offset < 0:
            raise ValueError("offset must be zero or greater.")
        if limit < 1 or limit > 100:
            raise ValueError("limit must be between 1 and 100.")

        # Workspace-level activity such as sign-in is scoped to the user.
        activities_by_id = {
            activity.activity_id: activity
            for activity in self._activity_service.get_recent(
                owner_user_id=owner_user_id,
                limit=offset + limit + 1,
            )
        }

        # Owned Data Models are automatically visible to the user.
        owned_models = self._data_model_repository.get_by_owner_user_id(
            owner_user_id=owner_user_id,
        )

        visible_data_model_ids = {
            data_model.data_model_id
            for data_model in owned_models
        }

        # Shared Data Models are visible through Contributor/Viewer access.
        access_records = self._data_model_access_repository.get_by_user_id(
            user_id=owner_user_id,
        )

        for access in access_records:
            data_model = self._data_model_repository.get_by_id_any(
                data_model_id=access.data_model_id,
            )

            if data_model is not None:
                visible_data_model_ids.add(data_model.data_model_id)

        # Fetch enough records from each source to build the requested
        # globally sorted page and its has-more sentinel.
        fetch_limit = offset + limit + 1
        for data_model_id in visible_data_model_ids:
            for activity in self._activity_service.get_by_data_model_id(
                data_model_id=data_model_id,
                limit=fetch_limit,
            ):
                activities_by_id[activity.activity_id] = activity

        activities = sorted(
            activities_by_id.values(),
            key=lambda activity: (
                activity.timestamp,
                activity.activity_id,
            ),
            reverse=True,
        )

        page_with_sentinel = activities[offset : offset + limit + 1]
        has_more = len(page_with_sentinel) > limit
        page = page_with_sentinel[:limit]

        return [
            self._to_workspace_activity(
                activity=activity,
                viewer_user_id=owner_user_id,
            )
            for activity in page
        ], has_more

    def get_data_model_activity(
        self,
        data_model_id: str,
        viewer_user_id: str,
    ) -> list[WorkspaceActivity]:
        """Return recent activity for a visible Data Model."""

        activities = self._activity_service.get_by_data_model_id(
            data_model_id=data_model_id,
            limit=50,
        )

        return [
            self._to_workspace_activity(
                activity=activity,
                viewer_user_id=viewer_user_id,
            )
            for activity in activities
        ]

    def get_activity(
        self,
        owner_user_id: str,
    ) -> list[WorkspaceActivity]:
        """Return the ten most recent activities for the workspace dashboard."""

        activities, _ = self.get_activity_page(
            owner_user_id=owner_user_id,
            offset=0,
            limit=10,
        )
        return activities

    def _to_workspace_activity(

        self,
        activity: Activity,
        viewer_user_id: str,
    ) -> WorkspaceActivity:
        try:
            activity_type = ActivityType(activity.type)
        except ValueError:
            activity_type = ActivityType.USER_SIGNED_IN

        presentation = ACTIVITY_PRESENTATION[activity_type]

        data_model = "FORGE"

        if activity.data_model_id:
            data_model_entity = self._data_model_repository.get_by_id_any(
                data_model_id=activity.data_model_id,
            )

            if data_model_entity is not None:
                data_model = data_model_entity.name
            elif activity.metadata:
                historical_name = activity.metadata.get("data_model_name")

                if isinstance(historical_name, str) and historical_name.strip():
                    data_model = historical_name

        actor_name = "FORGE"
        actor = self._user_repository.get_by_id(
            user_id=activity.actor_user_id,
        )

        if actor is not None:
            actor_name = (
                "You"
                if actor.user_id == viewer_user_id
                else actor.display_name
            )

        target_name: str | None = None

        if activity.metadata:
            target_user_id = activity.metadata.get("target_user_id")

            if isinstance(target_user_id, str) and target_user_id.strip():
                target_user = self._user_repository.get_by_id(
                    user_id=target_user_id,
                )

                if target_user is not None:
                    target_name = target_user.display_name

        description = build_activity_description(
            activity=activity,
            actor_name=actor_name,
            target_name=target_name,
            data_model=data_model,
        )

        return WorkspaceActivity(
            action=activity.title,
            description=description,
            data_model=data_model,
            actor=actor_name,
            target=target_name,
            time=activity.timestamp.isoformat(),
            icon=presentation.icon,
            accent=presentation.accent,
        )
