"""create_relationship_request_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for creating a specification relationship.

Responsibilities:
-----------------
- Define the source and target entities.
- Validate the relationship type.
- Represent participation requirements for both endpoints."""

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RelationshipParticipation,
    RelationshipType,
)
from pydantic import BaseModel, ConfigDict, Field


class CreateRelationshipRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_entity: str = Field(min_length=1)
    target_entity: str = Field(min_length=1)

    type: RelationshipType

    source_participation: RelationshipParticipation = RELATIONSHIP_PARTICIPATION_MANDATORY
    target_participation: RelationshipParticipation = RELATIONSHIP_PARTICIPATION_MANDATORY
