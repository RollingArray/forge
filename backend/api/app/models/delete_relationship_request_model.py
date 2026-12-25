"""delete_relationship_request_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for identifying a specification relationship for deletion.

Responsibilities:
-----------------
- Represent the source and target relationship endpoints.
- Validate the relationship type.
- Capture endpoint participation requirements."""

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RelationshipParticipation,
    RelationshipType,
)
from pydantic import BaseModel, ConfigDict, Field
from app.models.relationship_endpoint_value import RelationshipEndpointValue


class DeleteRelationshipRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: RelationshipEndpointValue = Field(...)
    target: RelationshipEndpointValue = Field(...)

    type: RelationshipType

    source_participation: RelationshipParticipation = RELATIONSHIP_PARTICIPATION_MANDATORY
    target_participation: RelationshipParticipation = RELATIONSHIP_PARTICIPATION_MANDATORY
