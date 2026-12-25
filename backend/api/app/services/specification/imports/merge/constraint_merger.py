"""
constraint_merger.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Merge field constraint definitions.

Responsibilities:
-----------------
- Validate entity and field references.
- Validate operators and constraint values.
- Detect duplicate and conflicting constraints.
"""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes

from typing import Any

from app.constants.specification_vocabulary import CONSTRAINT_OPERATORS_BY_FIELD_TYPE
from .context import MergeContext


def merge_constraints(service: Any, context: MergeContext) -> None:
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

    for item in converted.get("constraints", []):
                row = item["row_number"]
                entity_name = item["entity"]
                field_name = item["field"]
                entity = self._entity_by_name(candidate, entity_name)

                if entity is None:
                    self._record_issue(
                        issues, "constraints", row,
                        f"Unknown entity: {entity_name}.",
                    )
                    continue

                field = self._field_by_name(entity, field_name)
                if field is None:
                    self._record_issue(
                        issues, "constraints", row,
                        f"Unknown field: {entity_name}.{field_name}.",
                    )
                    continue

                field_type = field.get("type")
                operator = item["operator"]
                allowed_operators = CONSTRAINT_OPERATORS_BY_FIELD_TYPE
                if operator not in allowed_operators.get(field_type, frozenset()):
                    self._record_issue(
                        issues, "constraints", row,
                        f"Operator {operator!r} is not supported for "
                        f"{field_type} fields.",
                    )
                    continue

                raw_value = item["raw_value"]
                try:
                    if field_type == specification_codes.FIELD_TYPE_INTEGER:
                        parsed_value = self._optional_integer(raw_value)
                        if parsed_value is None:
                            raise ValueError("Constraint value is required.")
                    elif field_type == specification_codes.FIELD_TYPE_DECIMAL:
                        parsed_value = self._optional_decimal_text(raw_value)
                        if parsed_value is None:
                            raise ValueError("Constraint value is required.")
                    else:
                        parsed_value = raw_value
                except ValueError as exc:
                    self._record_issue(
                        issues, "constraints", row, str(exc), "value"
                    )
                    continue

                definition = {
                    "entity": entity_name,
                    "field": field_name,
                    "operator": operator,
                    "value": parsed_value,
                }

                if definition in candidate["constraints"]:
                    self._classify(
                        already_present, "constraints", row, definition,
                        "Constraint is already present.",
                    )
                    continue

                candidate["constraints"].append(definition)
                self._classify(
                    additions, "constraints", row, definition,
                    "Constraint will be added.",
                )
