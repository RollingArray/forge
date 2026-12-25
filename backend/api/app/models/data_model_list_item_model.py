"""
File: data_model_list_item_model.py
Title: Data Model List Item Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the API representation of a data model in listing responses.

Responsibilities:
-----------------
- Identify the data model and its owner.
- Expose the model name, description, color, tags, and status.
- Include creation and update timestamps.
- Represent the current user's access role.
- Expose entity and relationship summary counts.
"""

from datetime import datetime
from pydantic import BaseModel, Field

from app.constants.data_model_access import DataModelEffectiveAccessRole


class DataModelListItemModel(BaseModel):
    """API representation of a Data Model visible to the current user."""

    data_model_id: str
    owner_user_id: str
    name: str
    description: str
    color: str
    tags: list[str] = Field(default_factory=list, max_length=20)
    status: str
    created_at: datetime
    updated_at: datetime
    access_role: DataModelEffectiveAccessRole

    entities: int = Field(default=0, ge=0)
    relationships: int = Field(default=0, ge=0)
