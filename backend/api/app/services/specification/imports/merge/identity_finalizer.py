"""
identity_finalizer.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Finalize entity identity definitions.

Responsibilities:
-----------------
- Validate composite identity positions.
- Build ordered identity definitions.
- Record identity-related issues.
"""

from __future__ import annotations

from typing import Any
from .context import MergeContext


def finalize_identities(service: Any, context: MergeContext) -> None:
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

    for entity_name, positions in identity_positions.items():
                if not positions:
                    continue
                ordered_positions = sorted(positions)
                expected_positions = list(range(1, len(ordered_positions) + 1))
                if ordered_positions != expected_positions:
                    message = (
                        f"Identity positions for {entity_name} must be "
                        "contiguous and start at 1."
                    )
                    self._record_issue(
                        issues, "fields_and_keys", None, message,
                        "identity_position",
                    )
                    continue

                entity = self._entity_by_name(candidate, entity_name)
                if entity is not None:
                    ordered_fields = [
                        positions[position]
                        for position in expected_positions
                    ]
                    if ordered_fields:
                        entity["identity"] = {"fields": ordered_fields}
