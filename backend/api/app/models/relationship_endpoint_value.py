"""relationship_endpoint_value.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Shared type alias for relationship endpoint representations.

Responsibilities:
-----------------
- Allow an endpoint to be represented by an entity identifier.
- Allow an endpoint to include an entity and its participating fields.
- Reuse the endpoint request model across relationship contracts."""

from app.models.relationship_endpoint_request_model import RelationshipEndpointRequest

RelationshipEndpointValue = str | RelationshipEndpointRequest
