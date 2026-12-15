"""Favorite Response Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Favorite details returned to the authenticated user.

Responsibilities:
-----------------
- Declare typed model fields: favorite_id, resource_type, data_model_id, data_model_name, job_id, entity_name, status, created_at.
- Provide a structured representation for the relevant FORGE API or service workflow."""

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
