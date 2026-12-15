"""relationship_endpoint_request_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Structured request model for a relationship endpoint.

Responsibilities:
-----------------
- Identify the endpoint entity.
- Specify the fields participating in the relationship.
- Reject unexpected request properties."""

from pydantic import BaseModel, ConfigDict, Field


class RelationshipEndpointRequest(BaseModel):
    """Complete endpoint definition for a relationship."""

    model_config = ConfigDict(extra="forbid")

    entity: str = Field(min_length=1)
    fields: list[str] = Field(min_length=1)
