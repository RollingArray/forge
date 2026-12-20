"""
identity_initializer.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Initialize identity tracking for existing entities.

Responsibilities:
-----------------
- Read existing entity identity definitions.
- Initialize identity position maps.
- Track existing identity members.
"""

from __future__ import annotations

from typing import Any
from .context import MergeContext


def initialize_identity_maps(service: Any, context: MergeContext) -> None:
    self = service
    candidate = context.candidate
    converted = context.converted
    additions = context.additions
    already_present = context.already_present
    conflicts = context.conflicts
    issues = context.issues
    seen_entities = context.seen_entities
    seen_fields = context.seen_fields
    seen_foreign_keys = context.seen_foreign_keys
    seen_relationships = context.seen_relationships
    seen_constraints = context.seen_constraints
    identity_positions = context.identity_positions
    identity_members = context.identity_members

    for entity in candidate["entities"]:
                entity_name = entity.get("name")
                identity_fields = list(
                    (entity.get("identity") or {}).get("fields") or []
                )
                identity_members[entity_name] = set(identity_fields)
                identity_positions[entity_name] = {
                    position: field_name
                    for position, field_name in enumerate(identity_fields, 1)
                }
