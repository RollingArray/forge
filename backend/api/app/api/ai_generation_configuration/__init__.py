"""
ai_generation_configuration.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Exposes data-model-level AI generation configuration endpoints.

Responsibilities:
------------------
- Retrieve effective AI generation settings and user overrides.
- Save and reset configuration overrides for a data model.
- Enforce authentication and data-model access permissions.
"""

# Data-model-level AI generation configuration endpoints.

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser
from app.models.ai_generation_configuration_model import (
    AIGenerationConfigurationResponse,
    AIGenerationOverrides,
)
from app.services.ai.generation_configuration_service import (
    AIGenerationConfigurationService,
)
from app.services.data_model.data_model_access_service import DataModelAccessService


router = APIRouter(prefix="/data-models", tags=["AI Configuration"])

ai_generation_configuration_service = AIGenerationConfigurationService()
data_model_access_service = DataModelAccessService()


def _require_permission(data_model_id: str, user_id: str, permission: str) -> None:
    allowed = (
        data_model_access_service.can_view(data_model_id=data_model_id, user_id=user_id)
        if permission == "view"
        else data_model_access_service.can_edit(data_model_id=data_model_id, user_id=user_id)
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )


def _configuration_response(data_model_id: str) -> AIGenerationConfigurationResponse:
    return AIGenerationConfigurationResponse(
        effective=ai_generation_configuration_service.resolve_configuration(
            data_model_id=data_model_id,
        ),
        overrides=ai_generation_configuration_service.get_overrides(
            data_model_id=data_model_id,
        ),
    )


@router.get(
    "/{data_model_id}/ai-configuration",
    response_model=AIGenerationConfigurationResponse,
    status_code=status.HTTP_200_OK,
)
async def get_ai_generation_configuration(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIGenerationConfigurationResponse:
    _require_permission(data_model_id, user.user_id, "view")
    return _configuration_response(data_model_id)


@router.put(
    "/{data_model_id}/ai-configuration",
    response_model=AIGenerationConfigurationResponse,
    status_code=status.HTTP_200_OK,
)
async def save_ai_generation_configuration(
    data_model_id: str,
    request: AIGenerationOverrides,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIGenerationConfigurationResponse:
    _require_permission(data_model_id, user.user_id, "edit")
    ai_generation_configuration_service.save_overrides(
        data_model_id=data_model_id,
        updated_by_user_id=user.user_id,
        overrides=request,
    )
    return _configuration_response(data_model_id)


@router.delete(
    "/{data_model_id}/ai-configuration",
    response_model=AIGenerationConfigurationResponse,
    status_code=status.HTTP_200_OK,
)
async def reset_ai_generation_configuration(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> AIGenerationConfigurationResponse:
    _require_permission(data_model_id, user.user_id, "edit")
    ai_generation_configuration_service.reset_overrides(data_model_id=data_model_id)
    return _configuration_response(data_model_id)
