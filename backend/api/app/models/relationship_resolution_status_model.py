"""File: relationship_resolution_status_model.py

Relationship Resolution Status Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define canonical outcomes for shared relationship mapping resolution.

Responsibilities:
-----------------
- Represent successfully mapped relationships.
- Identify invalid relationship declarations.
- Identify unsupported relationship types.
- Identify unresolved foreign-key mappings.
"""

from enum import StrEnum


class RelationshipResolutionStatus(StrEnum):
    """Canonical outcomes produced by relationship mapping resolution."""

    MAPPED = "MAPPED"
    INVALID = "INVALID"
    UNSUPPORTED = "UNSUPPORTED"
    UNMAPPED = "UNMAPPED"
