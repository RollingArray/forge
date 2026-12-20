"""
foreign_key_merger.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Merge foreign-key definitions.

Responsibilities:
-----------------
- Validate source and target entities.
- Validate referenced fields and identities.
- Detect duplicate and conflicting foreign keys.
"""

from __future__ import annotations

from typing import Any
from .context import MergeContext


def merge_foreign_keys(service: Any, context: MergeContext) -> None:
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

    for item in converted.get("foreign_keys", []):
                row = item["row_number"]
                definition = deepcopy(item["definition"])
                source_entity_name = definition["source"]["entity"]
                target_entity_name = definition["target"]["entity"]
                source_fields = definition["source"]["fields"]

                if source_entity_name == target_entity_name:
                    message = "A foreign key must connect two different entities."
                    self._record_issue(issues, "foreign_keys", row, message)
                    continue

                source_entity = self._entity_by_name(
                    candidate, source_entity_name
                )
                target_entity = self._entity_by_name(
                    candidate, target_entity_name
                )
                if source_entity is None or target_entity is None:
                    missing = (
                        source_entity_name
                        if source_entity is None
                        else target_entity_name
                    )
                    message = f"Unknown foreign-key entity: {missing}."
                    self._record_issue(issues, "foreign_keys", row, message)
                    continue

                source_field_names = {
                    field.get("name")
                    for field in source_entity.get("fields", [])
                }
                missing_source_fields = [
                    name for name in source_fields
                    if name not in source_field_names
                ]
                if missing_source_fields:
                    message = (
                        "Unknown source field(s): "
                        + ", ".join(missing_source_fields)
                        + "."
                    )
                    self._record_issue(issues, "foreign_keys", row, message)
                    continue

                target_identity = list(
                    (target_entity.get("identity") or {}).get("fields") or []
                )
                if not target_identity:
                    message = (
                        f"Target entity {target_entity_name} must define "
                        "identity fields before it can be referenced."
                    )
                    self._record_issue(issues, "foreign_keys", row, message)
                    continue

                if len(source_fields) != len(target_identity):
                    message = (
                        "The number of source fields must match the number "
                        "of target identity fields."
                    )
                    self._record_issue(issues, "foreign_keys", row, message)
                    continue

                definition["target"]["fields"] = target_identity
                name = definition["name"]

                if name in seen_foreign_keys:
                    self._record_issue(
                        issues, "foreign_keys", row,
                        f"Duplicate foreign-key row in this import: {name}.",
                    )
                    continue
                seen_foreign_keys.add(name)

                existing = next(
                    (
                        foreign_key
                        for foreign_key in candidate["foreign_keys"]
                        if foreign_key.get("name") == name
                    ),
                    None,
                )
                if existing is not None:
                    if existing != definition:
                        message = (
                            f"Foreign key {name} already exists with a "
                            "different mapping. Existing mapping was preserved."
                        )
                        self._classify(
                            conflicts, "foreign_keys", row, definition, message
                        )
                        self._record_issue(issues, "foreign_keys", row, message)
                    else:
                        self._classify(
                            already_present, "foreign_keys", row, definition,
                            f"Foreign key {name} is already present.",
                        )
                    continue

                candidate["foreign_keys"].append(definition)
                self._classify(
                    additions, "foreign_keys", row, definition,
                    f"Foreign key {name} will be added.",
                )
