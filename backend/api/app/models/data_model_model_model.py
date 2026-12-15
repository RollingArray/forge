"""Data Model Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
API representation of a FORGE data model.

Responsibilities:
-----------------
- Declare typed model fields: data_model_id, owner_user_id, name, description, color, tags, status, created_at, updated_at.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from datetime import datetime

from pydantic import BaseModel, Field

class DataModelModel(BaseModel):
    """API representation of a FORGE data model."""

    data_model_id: str
    owner_user_id: str
    name: str
    description: str
    color: str
    tags: list[str]
    status: str
    created_at: datetime
    updated_at: datetime
