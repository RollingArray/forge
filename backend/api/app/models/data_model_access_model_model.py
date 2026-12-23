"""
File: data_model_access_model_model.py
Title: Data Model Access Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent a user's access grant for a FORGE data model.

Responsibilities:
-----------------
- Identify the data model and user associated with the access grant.
- Expose the user's display name and email address.
- Represent the assigned access role.
- Include the optional access grant timestamp.
- Support model construction from compatible object attributes.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

class DataModelAccessModel(BaseModel):
    """Represent a data model access record in the API."""

    model_config = ConfigDict(from_attributes=True)

    data_model_id: str
    user_id: str
    display_name: str
    email: str
    role: str
    granted_at: datetime | None
