"""Update Data Model Access Request Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the UpdateDataModelAccessRequestModel data model used by FORGE.

Responsibilities:
-----------------
- Declare typed model fields: role.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from pydantic import BaseModel, ConfigDict

from app.constants.data_model_access import DataModelAccessRole

class UpdateDataModelAccessRequestModel(BaseModel):
    role: DataModelAccessRole
