"""
specification_csv_replacement_constraint.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Convert replacement field constraint rows.

Responsibilities:
-----------------
- Validate constraint entity and field references.
- Validate operators and field types.
- Parse and validate constraint values.
- Detect duplicate constraint definitions.
"""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes

import copy
import json
from typing import Any

from app.services.specification.csv.replacement.errors import _SpecificationCsvConversionError
from app.services.shared.relationships.endpoint import (
    normalize_foreign_key_mappings,
    resolve_relationship_mapping,
)

class ReplacementConstraintMixin:
    def _convert_constraints(
        self,
        parsed: dict[str, Any],
        existing: list[dict[str, Any]],
        entities: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        field_types = {
            (entity.get("name"), field.get("name")): str(
                field.get("type", "")
            ).upper()
            for entity in entities
            if isinstance(entity, dict)
            for field in entity.get("fields", [])
            if isinstance(field, dict)
        }

        old_by_key: dict[str, list[dict[str, Any]]] = {}

        for item in existing:
            if not isinstance(item, dict):
                continue
            key = self._record_key([
                item.get("entity"),
                item.get("field"),
                item.get("operator"),
            ])
            old_by_key.setdefault(key, []).append(item)

        result = []

        for row in parsed["rows"]:
            values = row["values"]
            number = row["row_number"]

            entity = values.get("entity", "").strip()
            field = values.get("field", "").strip()
            operator = values.get("operator", "").strip()
            raw = values.get("value", "")

            key = self._record_key([entity, field, operator])
            matches = old_by_key.get(key, [])

            if len(matches) > 1:
                raise _SpecificationCsvConversionError(
                    "constraints",
                    number,
                    "operator",
                    "multiple existing constraints match this entity, "
                    "field and operator.",
                )

            old = matches[0] if matches else {}
            old_value = old.get("value")
            field_type = field_types.get((entity, field))

            # DECIMAL comparison values must remain strings. Converting them
            # through float loses precision and violates canonical validation.
            if field_type == specification_codes.FIELD_TYPE_DECIMAL:
                stripped = raw.strip()
                value = stripped if stripped else None
            elif old and isinstance(old_value, str):
                value = raw
            elif old and isinstance(old_value, bool):
                if raw.strip().lower() not in {"true", "false"}:
                    raise _SpecificationCsvConversionError(
                        "constraints",
                        number,
                        "value",
                        "value must be true or false.",
                    )
                value = raw.strip().lower() == "true"
            elif old and isinstance(old_value, int):
                try:
                    value = int(raw)
                except ValueError as exc:
                    raise _SpecificationCsvConversionError(
                        "constraints",
                        number,
                        "value",
                        "value must be an integer.",
                    ) from exc
            elif old and isinstance(old_value, float):
                try:
                    value = float(raw)
                except ValueError as exc:
                    raise _SpecificationCsvConversionError(
                        "constraints",
                        number,
                        "value",
                        "value must be numeric.",
                    ) from exc
            elif old and old_value is None and raw == "":
                value = None
            else:
                # New legacy values: infer only unambiguous numeric scalars.
                stripped = raw.strip()
                try:
                    value = int(stripped)
                except ValueError:
                    try:
                        value = float(stripped)
                    except ValueError:
                        value = raw

            metadata = {
                name: item for name, item in old.items()
                if name not in {"entity", "field", "operator", "value"}
            }

            constraint = copy.deepcopy(metadata)
            constraint.update({
                "entity": entity,
                "field": field,
                "operator": operator,
                "value": value,
            })
            result.append(constraint)

        return result
