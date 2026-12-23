"""
File: favorite_response_model_model.py
Title: Favorite Response Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent a favorite resource returned to an authenticated FORGE user.

Responsibilities:
-----------------
- Identify the favorite and its resource type.
- Expose the associated data model and its display name.
- Include optional job and generated entity references.
- Report resource status and favorite creation time.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, model_validator

from app.interfaces.favorite import FavoriteResourceType, JOB_RESOURCE_TYPES

class FavoriteResponseModel(BaseModel):
    """Favorite details returned to the authenticated user."""

    favorite_id: str
    resource_type: FavoriteResourceType
    data_model_id: str
    data_model_name: str
    job_id: str | None
    entity_name: str | None = None
    status: str | None = None
    created_at: datetime
