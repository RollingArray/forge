"""
File: grant_data_model_access_request_model_model.py
Title: Grant Data Model Access Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a request to grant a user access to a FORGE data model.

Responsibilities:
-----------------
- Identify the user receiving access.
- Specify the data model access role to grant.
- Use the shared access-role enumeration.
"""

from pydantic import BaseModel, ConfigDict

from app.constants.data_model_access import DataModelAccessRole

class GrantDataModelAccessRequestModel(BaseModel):
    """Request to grant a user access to a data model."""

    user_id: str
    role: DataModelAccessRole
