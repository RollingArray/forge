"""
Foreign Key Validation Coordinator

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinate deterministic foreign-key validation.

Responsibilities:
-----------------
- Prepare shared foreign-key validation state.
- Preserve declaration iteration and diagnostic order.
- Coordinate structure and mapping validation.
- Return the set of valid foreign-key names.
"""


from typing import Any

from .structure import validate_foreign_key_structure
from .mappings import validate_foreign_key_mapping


def validate_foreign_keys(
    specification: dict[str, Any],
    entity_names: set[str],
    fields_by_entity: dict[str, set[str]],
    add,
) -> set[str]:
    foreign_keys = specification.get('foreign_keys', [])

    valid_foreign_key_names: set[str] = set()

    seen_names: set[str] = set()

    seen_mappings: set[tuple] = set()

    name_counts: dict[str, int] = {}

    for item in foreign_keys:
        if isinstance(item, dict) and isinstance(item.get('name'), str):
            candidate_name = item['name'].strip()
            if candidate_name:
                name_counts[candidate_name] = name_counts.get(candidate_name, 0) + 1

    seen_source_fields: dict[tuple[str, str], str] = {}

    field_maps = {}

    for entity in specification.get('entities', []):
        if not isinstance(entity, dict):
            continue
        entity_name = entity.get('name')
        fields = entity.get('fields', [])
        if not isinstance(entity_name, str) or not isinstance(fields, list):
            continue
        field_maps[entity_name.strip()] = {field.get('name'): field for field in fields if isinstance(field, dict) and isinstance(field.get('name'), str)}

    for foreign_key in foreign_keys:
        prepared = validate_foreign_key_structure(
            foreign_key=foreign_key,
            entity_names=entity_names,
            name_counts=name_counts,
            seen_names=seen_names,
            field_maps=field_maps,
            add=add,
        )

        if prepared is None:
            continue

        (
            name,
            source_entity,
            target_entity,
            source_fields,
            target_fields,
            expected_name,
            valid,
            source_map,
            target_map,
        ) = prepared

        validate_foreign_key_mapping(
            specification=specification,
            entity_names=entity_names,
            name=name,
            source_entity=source_entity,
            target_entity=target_entity,
            source_fields=source_fields,
            target_fields=target_fields,
            expected_name=expected_name,
            valid=valid,
            source_map=source_map,
            target_map=target_map,
            seen_source_fields=seen_source_fields,
            seen_mappings=seen_mappings,
            valid_foreign_key_names=valid_foreign_key_names,
            add=add,
        )

    return valid_foreign_key_names
