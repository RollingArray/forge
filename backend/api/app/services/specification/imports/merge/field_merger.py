"""
field_merger.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Merge field definitions and identity membership.

Responsibilities:
-----------------
- Validate and merge field definitions.
- Detect duplicate and conflicting fields.
- Track composite identity positions.
"""

from __future__ import annotations

from typing import Any
from .context import MergeContext


def merge_fields(service: Any, context: MergeContext) -> None:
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

    for item in converted.get("fields_and_keys", []):
                row = item["row_number"]
                entity_name = item["entity"]
                field = item["field"]
                field_name = field["name"]
                position = item.get("identity_position")
                natural_key = (entity_name, field_name)

                if natural_key in seen_fields:
                    self._record_issue(
                        issues, "fields_and_keys", row,
                        f"Duplicate field row in this import: "
                        f"{entity_name}.{field_name}.",
                    )
                    continue
                seen_fields.add(natural_key)

                entity = self._entity_by_name(candidate, entity_name)
                if entity is None:
                    message = (
                        f"Unknown entity {entity_name} for field {field_name}. "
                        "Add the entity in the Entities section first."
                    )
                    self._record_issue(
                        issues, "fields_and_keys", row, message, "entity"
                    )
                    continue

                existing_field = self._field_by_name(entity, field_name)
                if existing_field is not None:
                    if existing_field != field:
                        message = (
                            f"Field {entity_name}.{field_name} already exists "
                            "with a different definition. Existing field was preserved."
                        )
                        self._classify(
                            conflicts, "fields_and_keys", row, field, message
                        )
                        self._record_issue(
                            issues, "fields_and_keys", row, message
                        )
                        continue

                    self._classify(
                        already_present, "fields_and_keys", row, field,
                        f"Field {entity_name}.{field_name} is already present.",
                    )
                else:
                    entity.setdefault("fields", []).append(deepcopy(field))
                    self._classify(
                        additions, "fields_and_keys", row, field,
                        f"Field {entity_name}.{field_name} will be added.",
                    )

                if position is None:
                    continue

                current_positions = identity_positions.setdefault(
                    entity_name, {}
                )
                current_members = identity_members.setdefault(
                    entity_name, set()
                )
                occupied = current_positions.get(position)

                if occupied is not None and occupied != field_name:
                    message = (
                        f"Identity position {position} for {entity_name} "
                        f"is already occupied by {occupied}, not {field_name}."
                    )
                    self._classify(
                        conflicts, "fields_and_keys", row, field, message
                    )
                    self._record_issue(
                        issues, "fields_and_keys", row, message,
                        "identity_position",
                    )
                    continue

                existing_position = next(
                    (
                        existing_position
                        for existing_position, existing_name
                        in current_positions.items()
                        if existing_name == field_name
                    ),
                    None,
                )
                if (
                    existing_position is not None
                    and existing_position != position
                ):
                    message = (
                        f"{entity_name}.{field_name} is already identity "
                        f"position {existing_position}, not {position}."
                    )
                    self._classify(
                        conflicts, "fields_and_keys", row, field, message
                    )
                    self._record_issue(
                        issues, "fields_and_keys", row, message,
                        "identity_position",
                    )
                    continue

                current_positions[position] = field_name
                current_members.add(field_name)
