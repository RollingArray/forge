"""Specification Relationship Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Compatibility facade for specification_relationship_model.py.

Responsibilities:
-----------------
- Re-export model definitions from their dedicated modules.
- Preserve established import paths for existing FORGE application code.
- Keep model ownership and implementation in the dedicated model modules."""

from app.models.relationship_endpoint_request_model import RelationshipEndpointRequest
from app.models.create_relationship_request_model import CreateRelationshipRequest
from app.models.delete_relationship_request_model import DeleteRelationshipRequest
from app.models.update_relationship_request_model import UpdateRelationshipRequest

from app.models.relationship_endpoint_value import RelationshipEndpointValue
