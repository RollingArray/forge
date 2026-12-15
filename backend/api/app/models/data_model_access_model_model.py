"""Data Model Access Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent a data model access record in the API.

Responsibilities:
-----------------
- Declare typed model fields: data_model_id, user_id, display_name, email, role, granted_at.
- Provide a structured representation for the relevant FORGE API or service workflow."""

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
