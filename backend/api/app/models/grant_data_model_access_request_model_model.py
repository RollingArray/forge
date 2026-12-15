"""Grant Data Model Access Request Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to grant a user access to a data model.

Responsibilities:
-----------------
- Declare typed model fields: user_id, role.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from pydantic import BaseModel, ConfigDict

from app.constants.data_model_access import DataModelAccessRole

class GrantDataModelAccessRequestModel(BaseModel):
    """Request to grant a user access to a data model."""

    user_id: str
    role: DataModelAccessRole
