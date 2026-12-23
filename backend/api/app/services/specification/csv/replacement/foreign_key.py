"""
specification_csv_replacement_foreign_key.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Convert replacement foreign-key rows.

Responsibilities:
-----------------
- Validate source and target entity references.
- Resolve source fields and target identities.
- Preserve foreign-key metadata.
- Detect duplicate and ambiguous foreign-key mappings.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from app.services.specification.csv.replacement.errors import _SpecificationCsvConversionError
from app.services.shared.relationships.endpoint import (
    normalize_foreign_key_mappings,
    resolve_relationship_mapping,
)

class ReplacementForeignKeyMixin:
    def _convert_foreign_keys(
        self,
        parsed: dict[str, Any],
        entities: list[dict[str, Any]],
        existing: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        entity_lookup = {
            entity.get("name"): entity
            for entity in entities
            if isinstance(entity, dict)
        }

        old_by_key: dict[str, list[dict[str, Any]]] = {}
        for item in existing:
            if not isinstance(item, dict):
                continue
            source = item.get("source") or {}
            target = item.get("target") or {}
            if not isinstance(source, dict) or not isinstance(target, dict):
                continue

            key = self._record_key([
                source.get("entity"),
                source.get("fields", []),
                target.get("entity"),
            ])
            old_by_key.setdefault(key, []).append(item)

        result = []

        for row in parsed["rows"]:
            values = row["values"]
            number = row["row_number"]

            source_entity = values.get("source_entity", "").strip()
            target_entity = values.get("target_entity", "").strip()

            try:
                source_fields = self._json_value(
                    values.get("source_fields", ""),
                    "source_fields",
                    number,
                )
            except ValueError as exc:
                raise _SpecificationCsvConversionError(
                    "foreign_keys",
                    number,
                    "source_fields",
                    "source_fields must contain valid JSON.",
                ) from exc

            if (
                not isinstance(source_fields, list)
                or not source_fields
                or any(not isinstance(field, str) or not field.strip()
                       for field in source_fields)
            ):
                raise _SpecificationCsvConversionError(
                    "foreign_keys",
                    number,
                    "source_fields",
                    "source_fields must be a non-empty JSON array of field names.",
                )

            key = self._record_key([
                source_entity, source_fields, target_entity
            ])
            matches = old_by_key.get(key, [])

            # A deleted entity removes its dependent existing FK. Do not
            # silently discard a genuinely new declaration with an unknown
            # entity name.
            source_exists = source_entity in entity_lookup
            target_exists = target_entity in entity_lookup

            if not source_exists or not target_exists:
                existing_pair = [
                    item for item in existing
                    if isinstance(item, dict)
                    and (item.get("source") or {}).get("entity") == source_entity
                    and (item.get("target") or {}).get("entity") == target_entity
                ]
                if existing_pair:
                    continue
                missing_column = (
                    "source_entity" if not source_exists else "target_entity"
                )
                raise _SpecificationCsvConversionError(
                    "foreign_keys",
                    number,
                    missing_column,
                    f"unknown source or target entity "
                    f"({source_entity!r}, {target_entity!r}).",
                )

            if len(matches) > 1:
                raise _SpecificationCsvConversionError(
                    "foreign_keys",
                    number,
                    "source_fields",
                    "multiple existing foreign keys match this legacy "
                    "declaration. The original CSV format cannot distinguish them.",
                )

            old = matches[0] if matches else {}
            old_source = old.get("source") or {}
            old_target = old.get("target") or {}

            target = entity_lookup[target_entity]
            identity = target.get("identity") or {}
            identity_fields = (
                identity.get("fields")
                if isinstance(identity, dict)
                else None
            )

            old_target_fields = (
                old_target.get("fields")
                if isinstance(old_target, dict)
                else None
            )

            # Prefer the current identity when it has a compatible arity.
            # Otherwise retain the old explicit mapping for an unchanged FK.
            if (
                isinstance(identity_fields, list)
                and identity_fields
                and len(identity_fields) == len(source_fields)
            ):
                target_fields = list(identity_fields)
            elif (
                isinstance(old_target_fields, list)
                and len(old_target_fields) == len(source_fields)
            ):
                target_fields = list(old_target_fields)
            else:
                raise _SpecificationCsvConversionError(
                    "foreign_keys",
                    number,
                    "target_entity",
                    f"cannot derive a compatible target-field mapping for "
                    f"{target_entity!r}. The target identity and existing FK "
                    "mapping do not provide a matching number of fields.",
                )

            record_metadata = {
                name: value for name, value in old.items()
                if name not in {"name", "source", "target"}
            }
            source_metadata = {
                name: value for name, value in old_source.items()
                if name not in {"entity", "fields"}
            } if isinstance(old_source, dict) else {}
            target_metadata = {
                name: value for name, value in old_target.items()
                if name not in {"entity", "fields"}
            } if isinstance(old_target, dict) else {}

            name = old.get("name") or (
                f"FK_{source_entity}_{'_'.join(source_fields)}_{target_entity}"
            )

            source_record = copy.deepcopy(source_metadata)
            source_record.update({
                "entity": source_entity,
                "fields": source_fields,
            })

            target_record = copy.deepcopy(target_metadata)
            target_record.update({
                "entity": target_entity,
                "fields": target_fields,
            })

            foreign_key = copy.deepcopy(record_metadata)
            foreign_key.update({
                "name": name,
                "source": source_record,
                "target": target_record,
            })
            result.append(foreign_key)

        return result
