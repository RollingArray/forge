"""
File: router.py
Title: Central API Router

Author:
-------
Ranjoy Sen

Purpose:
--------
Centralize registration of FORGE API domain routers.

Responsibilities:
-----------------
- Register authentication and identity endpoints.
- Register data model and specification endpoints.
- Register generation and workspace endpoints.
- Register AI and supporting API domains.
- Provide one application-facing API router.
"""

from fastapi import APIRouter

from app.api.auth import router as authentication_router
from app.api.data_models import router as data_models_router
from app.api.data_model_access import router as data_model_access_router
from app.api.specification import router as specification_router
from app.api.generation import router as generation_router
from app.api.workspace import router as workspace_router
from app.api.users import router as users_router
from app.api.favorites import router as favorites_router
from app.api.ai import router as ai_router
from app.api.patterns import router as patterns_router
from app.api.ai_generation_configuration import (
    router as ai_generation_configuration_router,
)


router = APIRouter()

router.include_router(authentication_router)
router.include_router(data_models_router)
router.include_router(data_model_access_router)
router.include_router(specification_router)
router.include_router(generation_router)
router.include_router(workspace_router)
router.include_router(users_router)
router.include_router(favorites_router)
router.include_router(ai_router)
router.include_router(patterns_router)
router.include_router(ai_generation_configuration_router)
