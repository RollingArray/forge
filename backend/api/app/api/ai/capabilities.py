"""
File: capabilities.py
Title: AI Capabilities API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose the current AI provider capability status.

Responsibilities:
-----------------
- Report AI provider availability.
- Return the configured provider and model details.
- Expose capability information through the AI API.
"""

from fastapi import APIRouter

from app.models.ai_capability_model import AICapabilityModel
from . import dependencies


router = APIRouter(tags=["AI"])

@router.get(
    "/capabilities",
    response_model=AICapabilityModel,
)
def get_ai_capabilities() -> AICapabilityModel:
    """Return the current FORGE AI capability status."""

    status_result = dependencies._ai_service.get_capabilities()

    return AICapabilityModel(
        available=status_result.available,
        provider=status_result.provider,
        mode=status_result.mode,
        model=status_result.model,
        message=status_result.message,
    )
