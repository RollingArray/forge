"""
File: __init__.py
Title: Data Model API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose data model lifecycle and execution context endpoints.

Responsibilities:
-----------------
- Create and update data models.
- Retrieve data model details and listings.
- Coordinate data model access and workspace services.
- Provide generation execution context.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.constants.data_model_access import DataModelAccessRole

from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.data_model_model import (
    CreateDataModelRequestModel,
    DataModelModel,
    UpdateDataModelRequestModel,
)
from app.models.data_model_list_item_model import DataModelListItemModel
from app.models.workspace_activity_model import WorkspaceActivityModel
from app.services.data_model.data_model_access_service import DataModelAccessService
from app.services.data_model.data_model_service import DataModelService
from app.api.workspace import workspace_service
from app.models.execution_context_model import (
    ExecutionContextDataModel,
    ExecutionContextJobModel,
    ExecutionContextResponse,
)
from app.models.generation_model import GenerationJobStatus
from app.api.generation.dependencies import generation_service



router = APIRouter(
    prefix="/data-models",
    tags=["Data Models"],
)

data_model_service = DataModelService()
data_model_access_service = DataModelAccessService()


@router.post(
    "",
    response_model=DataModelModel,
    status_code=status.HTTP_201_CREATED,
)
async def create_data_model(
    request: CreateDataModelRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> DataModelModel:
    """Create a new authenticated user's FORGE data model."""

    data_model = data_model_service.create_data_model(
        owner_user_id=user.user_id,
        name=request.name,
        description=request.description,
        color=request.color,
        tags=request.tags,
    )

    return DataModelModel(
        data_model_id=data_model.data_model_id,
        owner_user_id=data_model.owner_user_id,
        name=data_model.name,
        description=data_model.description,
        color=data_model.color,
        tags=data_model.tags,
        status=data_model.status,
        created_at=data_model.created_at,
        updated_at=data_model.updated_at,
    )


@router.post(
    "/{data_model_id}/duplicate",
    response_model=DataModelModel,
    status_code=status.HTTP_201_CREATED,
)
async def duplicate_data_model(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> DataModelModel:
    """Duplicate a data model owned by the authenticated user."""

    data_model = data_model_service.duplicate_data_model(
        data_model_id=data_model_id,
        owner_user_id=user.user_id,
    )

    if data_model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found or its specification is missing.",
        )

    return DataModelModel(
        data_model_id=data_model.data_model_id,
        owner_user_id=data_model.owner_user_id,
        name=data_model.name,
        description=data_model.description,
        color=data_model.color,
        tags=data_model.tags,
        status=data_model.status,
        created_at=data_model.created_at,
        updated_at=data_model.updated_at,
    )


@router.put(
    "/{data_model_id}",
    response_model=DataModelModel,
    status_code=status.HTTP_200_OK,
)
async def update_data_model(
    data_model_id: str,
    request: UpdateDataModelRequestModel,
    user: AuthUser = Depends(get_authenticated_user),
) -> DataModelModel:
    """Update an authenticated user's FORGE data model."""

    data_model = data_model_service.update_data_model(
        data_model_id=data_model_id,
        actor_user_id=user.user_id,
        name=request.name,
        description=request.description,
        color=request.color,
        tags=request.tags,
    )

    if data_model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return DataModelModel(
        data_model_id=data_model.data_model_id,
        owner_user_id=data_model.owner_user_id,
        name=data_model.name,
        description=data_model.description,
        color=data_model.color,
        tags=data_model.tags,
        status=data_model.status,
        created_at=data_model.created_at,
        updated_at=data_model.updated_at,
    )


@router.get(
    "/{data_model_id}/activity",
    response_model=list[WorkspaceActivityModel],
    status_code=status.HTTP_200_OK,
)
async def get_data_model_activity(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> list[WorkspaceActivityModel]:
    """Return activity for a Data Model visible to the authenticated user."""

    if not data_model_access_service.can_view(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    activities = workspace_service.get_data_model_activity(
        data_model_id=data_model_id,
        viewer_user_id=user.user_id,
    )

    return [
        WorkspaceActivityModel(
            action=activity.action,
            description=activity.description,
            data_model=activity.data_model,
            actor=activity.actor,
            target=activity.target,
            time=activity.time,
            icon=activity.icon,
            accent=activity.accent,
        )
        for activity in activities
    ]


@router.delete(
    "/{data_model_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_data_model(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> None:
    """Delete an authenticated user's FORGE data model."""

    deleted = data_model_service.delete_data_model(
        data_model_id=data_model_id,
        owner_user_id=user.user_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )


@router.get(
    "",
    response_model=list[DataModelListItemModel],
    status_code=status.HTTP_200_OK,
)
async def get_data_models(
    user: AuthUser = Depends(get_authenticated_user),
) -> list[DataModelListItemModel]:
    """Return FORGE data models visible to the authenticated user."""

    data_models = data_model_service.get_data_models(
        owner_user_id=user.user_id,
    )

    response: list[DataModelListItemModel] = []

    for data_model in data_models:
        entities, relationships = data_model_service.get_data_model_counts(
            data_model,
        )

        response.append(
            DataModelListItemModel(
                data_model_id=data_model.data_model_id,
                owner_user_id=data_model.owner_user_id,
                name=data_model.name,
                description=data_model.description,
                color=data_model.color,
                tags=data_model.tags,
                status=data_model.status,
                created_at=data_model.created_at,
                updated_at=data_model.updated_at,
                access_role=data_model_access_service.get_role(
                    data_model_id=data_model.data_model_id,
                    user_id=user.user_id,
                )
                or DataModelAccessRole.VIEWER,
                entities=entities,
                relationships=relationships,
            )
        )

    return response

@router.get(
    "/execution-context",
    response_model=ExecutionContextResponse,
    status_code=status.HTTP_200_OK,
)
async def get_execution_context(
    user: AuthUser = Depends(get_authenticated_user),
) -> ExecutionContextResponse:
    """Return minimal visible model and job context for navigation."""

    visible_models = data_model_service.get_data_models(
        owner_user_id=user.user_id,
    )
    response_models: list[ExecutionContextDataModel] = []

    for data_model in visible_models:
        if not data_model_access_service.can_view_results(
            data_model_id=data_model.data_model_id,
            user_id=user.user_id,
        ):
            continue

        jobs = generation_service.list_jobs(data_model.data_model_id)

        response_models.append(
            ExecutionContextDataModel(
                data_model_id=data_model.data_model_id,
                name=data_model.name,
                jobs=[
                    ExecutionContextJobModel(
                        job_id=job.job_id,
                        status=job.status,
                        progress=job.progress,
                        total_target_rows=job.total_target_rows,
                        total_generated_rows=job.total_generated_rows,
                        created_at=job.created_at,
                    )
                    for job in jobs
                ],
            )
        )

    return ExecutionContextResponse(data_models=response_models)
