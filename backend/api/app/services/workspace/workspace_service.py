"""File: workspace_service.py

Workspace Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide workspace-level business operations and activity aggregation.

Responsibilities:
-----------------
- Calculate workspace metrics.
- Retrieve available workspace templates.
- Retrieve paginated workspace activity.
- Retrieve activity associated with individual data models.
- Transform activity records into workspace activity representations.
- Build human-readable activity descriptions.
"""

from app.interfaces.data_model_repository import DataModelRepository
from app.interfaces.user_repository import UserRepository
from app.interfaces.workspace_activity import WorkspaceActivity
from app.interfaces.workspace_metrics import WorkspaceMetrics
from app.interfaces.workspace_template import WorkspaceTemplate
from app.repositories.json_activity_repository import JsonActivityRepository
from app.repositories.json_data_model_repository import JsonDataModelRepository
from app.repositories.json_data_model_access_repository import JsonDataModelAccessRepository
from app.repositories.json_user_repository import JsonUserRepository
from app.services.activity.activity_service import ActivityService
from app.services.workspace.activity_service import WorkspaceActivityService
from app.services.workspace.metrics_service import WorkspaceMetricsService


class WorkspaceService:
    def __init__(
        self,
        data_model_repository: DataModelRepository | None = None,
        activity_service: ActivityService | None = None,
        user_repository: UserRepository | None = None,
    ) -> None:
        self._data_model_repository = (
            data_model_repository
            if data_model_repository is not None
            else JsonDataModelRepository()
        )
        self._data_model_access_repository = JsonDataModelAccessRepository()
        self._activity_service = (
            activity_service
            if activity_service is not None
            else ActivityService(activity_repository=JsonActivityRepository())
        )
        self._user_repository = (
            user_repository
            if user_repository is not None
            else JsonUserRepository()
        )
        self._metrics_service = WorkspaceMetricsService(
            data_model_repository=self._data_model_repository,
        )
        self._workspace_activity_service = WorkspaceActivityService(
            data_model_repository=self._data_model_repository,
            data_model_access_repository=self._data_model_access_repository,
            activity_service=self._activity_service,
            user_repository=self._user_repository,
        )

    def get_metrics(self, owner_user_id: str) -> WorkspaceMetrics:
        return self._metrics_service.get_metrics(owner_user_id)

    def get_templates(self) -> list[WorkspaceTemplate]:
        return [
            WorkspaceTemplate(
                name="SAP Template",
                description="Common SAP tables with standard relationships",
                icon="table_view",
                accent="blue",
            ),
            WorkspaceTemplate(
                name="Manufacturing Template",
                description="MES and production data model",
                icon="factory",
                accent="green",
            ),
            WorkspaceTemplate(
                name="CRM Template",
                description="Customer and sales data model",
                icon="groups",
                accent="purple",
            ),
            WorkspaceTemplate(
                name="Blank Template",
                description="Start with an empty model",
                icon="description",
                accent="gray",
            ),
        ]

    def get_activity_page(
        self,
        owner_user_id: str,
        offset: int = 0,
        limit: int = 25,
    ) -> tuple[list[WorkspaceActivity], bool]:
        return self._workspace_activity_service.get_activity_page(
            owner_user_id=owner_user_id,
            offset=offset,
            limit=limit,
        )

    def get_data_model_activity(
        self,
        data_model_id: str,
        viewer_user_id: str,
    ) -> list[WorkspaceActivity]:
        return self._workspace_activity_service.get_data_model_activity(
            data_model_id=data_model_id,
            viewer_user_id=viewer_user_id,
        )

    def get_activity(self, owner_user_id: str) -> list[WorkspaceActivity]:
        return self._workspace_activity_service.get_activity(owner_user_id)
