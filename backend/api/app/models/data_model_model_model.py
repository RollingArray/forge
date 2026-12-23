"""
File: data_model_model_model.py
Title: Data Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the API representation of a FORGE data model.

Responsibilities:
-----------------
- Identify the data model and its owner.
- Expose the model name, description, color, and tags.
- Represent the current model status.
- Include creation and update timestamps.
"""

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
