"""
Specification replacement API router.

Author:
-------
Ranjoy Sen

Purpose:
--------
Organize FORGE specification API functionality.

Responsibilities:
-----------------
- Aggregate replacement export, preview, validation, and apply routes.
- Expose one router for all replacement endpoints.
- Keep replacement routes under the parent API prefix.
"""
from fastapi import APIRouter
from .export import router as export_router
from .preview import router as preview_router
from .validation import router as validation_router
from .apply import router as apply_router

router = APIRouter()
router.include_router(export_router)
router.include_router(preview_router)
router.include_router(validation_router)
router.include_router(apply_router)
