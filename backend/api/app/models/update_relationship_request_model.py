"""update_relationship_request_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for updating a specification relationship.

Responsibilities:
-----------------
- Identify the existing relationship definition.
- Carry the replacement relationship definition.
- Compose the existing create and delete relationship contracts."""

from pydantic import BaseModel, ConfigDict
from app.models.create_relationship_request_model import CreateRelationshipRequest
from app.models.delete_relationship_request_model import DeleteRelationshipRequest


class UpdateRelationshipRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    existing: DeleteRelationshipRequest
    relationship: CreateRelationshipRequest
