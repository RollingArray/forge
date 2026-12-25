"""
specification_csv_replacement_field.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Convert replacement field and key rows.

Responsibilities:
-----------------
- Validate field definitions and types.
- Validate identity strategies and starting values.
- Validate composite identity positions.
- Preserve existing field generation configuration.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from app.constants.specification_vocabulary import (
    FIELD_TYPE_IDENTIFIER,
    FIELD_TYPES,
    IDENTITY_STRATEGY_SEQUENTIAL_ID,
    IDENTITY_STRATEGY_VALUES,
)

from app.services.specification.csv.replacement.errors import _SpecificationCsvConversionError
from app.services.shared.relationships.endpoint import (
    normalize_foreign_key_mappings,
    resolve_relationship_mapping,
)

class ReplacementFieldMixin:
    def _convert_fields(
        self,
        parsed: dict[str, Any],
        entities: list[dict[str, Any]],
        entity_lookup: dict[str, dict[str, Any]],
        existing_specification: dict[str, Any],
    ) -> None:
        # Read prior field metadata from the untouched source specification.
        old_fields_by_entity: dict[str, dict[str, dict[str, Any]]] = {}
        for old_entity in existing_specification.get("entities", []):
            if not isinstance(old_entity, dict):
                continue
            entity_name = old_entity.get("name")
            if not isinstance(entity_name, str):
                continue
            old_fields_by_entity[entity_name] = {
                item.get("name"): item
                for item in old_entity.get("fields", [])
                if isinstance(item, dict) and isinstance(item.get("name"), str)
            }

        positions: dict[str, list[tuple[int, str, int]]] = {
            name: [] for name in entity_lookup
        }
        seen_fields: set[tuple[str, str]] = set()

        for row in parsed["rows"]:
            values = row["values"]
            number = row["row_number"]
            entity_name = values.get("entity", "").strip()
            field_name = values.get("field", "").strip()
            field_type = values.get("type", "").strip().upper()

            if entity_name not in entity_lookup:
                raise _SpecificationCsvConversionError(
                    section="fields_and_keys",
                    row=number,
                    column="entity",
                    message=f"unknown entity {entity_name!r}.",
                )
            if not field_name:
                raise _SpecificationCsvConversionError(
                    section="fields_and_keys",
                    row=number,
                    column="field",
                    message="field name is required.",
                )
            if field_type not in FIELD_TYPES:
                raise _SpecificationCsvConversionError(
                    section="fields_and_keys",
                    row=number,
                    column="type",
                    message=f"unsupported field type {field_type!r}.",
                )
            key = (entity_name, field_name)
            if key in seen_fields:
                raise _SpecificationCsvConversionError(
                    section="fields_and_keys",
                    row=number,
                    column="field",
                    message=f"duplicate field {entity_name}.{field_name}.",
                )
            seen_fields.add(key)

            old_field = old_fields_by_entity.get(entity_name, {}).get(field_name, {})
            field = copy.deepcopy(old_field)
            field["name"] = field_name
            field["type"] = field_type

            identity_strategy = values.get("identity_strategy", "").strip()
            identity = field.get("identity")
            identity = copy.deepcopy(identity) if isinstance(identity, dict) else {}
            identity_start_text = values.get("identity_start", "").strip()

            if identity_strategy:
                strategy = identity_strategy.upper()
                if strategy not in IDENTITY_STRATEGY_VALUES:
                    raise _SpecificationCsvConversionError(
                        section="fields_and_keys", row=number,
                        column="identity_strategy",
                        message="identity_strategy must be UUID or SEQUENTIAL_ID.",
                    )
                if field_type != FIELD_TYPE_IDENTIFIER:
                    raise _SpecificationCsvConversionError(
                        section="fields_and_keys", row=number,
                        column="identity_strategy",
                        message="identity_strategy is only supported for IDENTIFIER fields.",
                    )

                identity["strategy"] = strategy

                if strategy == IDENTITY_STRATEGY_SEQUENTIAL_ID:
                    if identity_start_text:
                        try:
                            identity_start = int(identity_start_text)
                        except ValueError as exc:
                            raise _SpecificationCsvConversionError(
                                section="fields_and_keys", row=number,
                                column="identity_start",
                                message="identity_start must be a positive whole number.",
                            ) from exc
                        if identity_start < 1:
                            raise _SpecificationCsvConversionError(
                                section="fields_and_keys", row=number,
                                column="identity_start",
                                message="identity_start must be at least 1.",
                            )
                    else:
                        identity_start = 1
                    identity["start"] = identity_start
                else:
                    if identity_start_text:
                        raise _SpecificationCsvConversionError(
                            section="fields_and_keys", row=number,
                            column="identity_start",
                            message="identity_start is only valid for SEQUENTIAL_ID.",
                        )
                    identity.pop("start", None)
            else:
                if identity_start_text:
                    raise _SpecificationCsvConversionError(
                        section="fields_and_keys", row=number,
                        column="identity_start",
                        message="identity_start requires identity_strategy SEQUENTIAL_ID.",
                    )
                identity.pop("strategy", None)
                identity.pop("start", None)
            if identity:
                field["identity"] = identity
            else:
                field.pop("identity", None)

            generation = self._convert_generation(
                values, old_field, number, field_type
            )
            if generation:
                field["generation"] = generation
            else:
                field.pop("generation", None)

            entity_lookup[entity_name]["fields"].append(field)

            position_text = values.get("identity_position", "").strip()
            if position_text:
                try:
                    position = int(position_text)
                except ValueError as exc:
                    raise _SpecificationCsvConversionError(
                        section="fields_and_keys",
                        row=number,
                        column="identity_position",
                        message=(
                            "identity_position must be a positive whole number."
                        ),
                    ) from exc
                if position < 1:
                    raise _SpecificationCsvConversionError(
                        section="fields_and_keys",
                        row=number,
                        column="identity_position",
                        message="identity_position must be at least 1.",
                    )
                positions[entity_name].append((position, field_name, number))

        for entity_name, entity in entity_lookup.items():
            entity_positions = positions[entity_name]
            seen_positions: set[int] = set()

            for position, _, row_number in entity_positions:
                if position in seen_positions:
                    raise _SpecificationCsvConversionError(
                        section="fields_and_keys",
                        row=row_number,
                        column="identity_position",
                        message=(
                            f"duplicate identity_position {position} "
                            f"for entity {entity_name!r}."
                        ),
                    )
                seen_positions.add(position)

            ordered = sorted(entity_positions)
            for expected_position, (position, _, row_number) in enumerate(
                ordered, start=1
            ):
                if position != expected_position:
                    raise _SpecificationCsvConversionError(
                        section="fields_and_keys",
                        row=row_number,
                        column="identity_position",
                        message=(
                            "identity_position values must be contiguous "
                            "starting at 1."
                        ),
                    )

            entity["identity"]["fields"] = [
                field_name for _, field_name, _ in ordered
            ]
