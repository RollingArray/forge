"""
File: update_data_model_access_request_model_model.py
Title: Update Data Model Access Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a request to change a user's access role for a FORGE data model.

Responsibilities:
-----------------
- Specify the replacement data model access role.
- Use the shared access-role enumeration.
- Provide the role update contract for access management workflows.
"""

from pydantic import BaseModel, ConfigDict

from app.constants.data_model_access import DataModelAccessRole

class UpdateDataModelAccessRequestModel(BaseModel):
    role: DataModelAccessRole
