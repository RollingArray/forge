"""File: endpoint.py

Relationship Endpoint Compatibility Facade

Author:
-------
Ranjoy Sen

Purpose:
--------
Preserve the established shared relationship utility import path.

Responsibilities:
-----------------
- Re-export canonical relationship models.
- Re-export endpoint parsing utilities.
- Re-export relationship mapping resolution.
- Preserve compatibility with existing service consumers.
"""

from app.models.relationship_resolution_status_model import RelationshipResolutionStatus
from app.services.shared.relationships.models import (
    ForeignKeyMapping,
    RelationshipEndpoint,
    RelationshipResolution,
)
from app.services.shared.relationships.parsing import (
    normalize_foreign_key_mappings,
    parse_relationship_endpoint,
)
from app.services.shared.relationships.resolution import (
    resolve_relationship_mapping,
)

__all__ = [
    "ForeignKeyMapping",
    "RelationshipEndpoint",
    "RelationshipResolution",
    "RelationshipResolutionStatus",
    "normalize_foreign_key_mappings",
    "parse_relationship_endpoint",
    "resolve_relationship_mapping",
]
