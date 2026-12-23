"""
Specification Relationship Mapping Helpers

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide pure helper functions for foreign-key names and relationship endpoint mappings.

Responsibilities:
-----------------
- Build deterministic names for specification foreign-key mappings.
- Construct ordered relationship endpoints from foreign-key definitions.
- Recognize current and legacy relationship-to-foreign-key mappings.
"""

from typing import Any
from app.services.shared.relationships.endpoint import parse_relationship_endpoint

def _build_foreign_key_name(
    source_entity: str,
    source_fields: list[str],
    target_entity: str,
) -> str:
    """Build a deterministic name that distinguishes mappings to the same target."""

    field_segment = "_".join(field.strip() for field in source_fields)
    return f"FK_{source_entity}_{field_segment}_{target_entity}"

def _relationship_endpoints_for_foreign_key(
    foreign_key: dict[str, Any],
    relationship_source_entity: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build complete ordered relationship endpoints from a foreign key."""

    fk_source = foreign_key.get("source")
    fk_target = foreign_key.get("target")

    if not isinstance(fk_source, dict) or not isinstance(fk_target, dict):
        raise ValueError("The compatible foreign key has an invalid structure.")

    source_entity = fk_source.get("entity")
    target_entity = fk_target.get("entity")
    source_fields = fk_source.get("fields")
    target_fields = fk_target.get("fields")

    if (
        not isinstance(source_entity, str)
        or not isinstance(target_entity, str)
        or not isinstance(source_fields, list)
        or not isinstance(target_fields, list)
        or not source_fields
        or len(source_fields) != len(target_fields)
        or any(not isinstance(item, str) or not item.strip()
               for item in source_fields + target_fields)
        or len(set(source_fields)) != len(source_fields)
        or len(set(target_fields)) != len(target_fields)
    ):
        raise ValueError("The compatible foreign key has an invalid field mapping.")

    fk_source_endpoint = {
        "entity": source_entity,
        "fields": list(source_fields),
    }
    fk_target_endpoint = {
        "entity": target_entity,
        "fields": list(target_fields),
    }

    if relationship_source_entity == source_entity:
        return fk_source_endpoint, fk_target_endpoint

    if relationship_source_entity == target_entity:
        return fk_target_endpoint, fk_source_endpoint

    raise ValueError(
        "The selected relationship source does not match the foreign key."
    )

def _relationship_uses_foreign_key(
    relationship: dict[str, Any],
    foreign_key: dict[str, Any],
) -> bool:
    """Check complete mappings and retain protection for legacy scalar records."""

    try:
        relationship_source = parse_relationship_endpoint(
            relationship.get("source"), "source"
        )
        relationship_target = parse_relationship_endpoint(
            relationship.get("target"), "target"
        )
    except ValueError:
        return False

    fk_source = foreign_key.get("source")
    fk_target = foreign_key.get("target")

    if not isinstance(fk_source, dict) or not isinstance(fk_target, dict):
        return False

    fk_source_entity = fk_source.get("entity")
    fk_target_entity = fk_target.get("entity")
    fk_source_fields = fk_source.get("fields")
    fk_target_fields = fk_target.get("fields")

    if (
        not isinstance(fk_source_entity, str)
        or not isinstance(fk_target_entity, str)
        or not isinstance(fk_source_fields, list)
        or not isinstance(fk_target_fields, list)
        or not fk_source_fields
        or len(fk_source_fields) != len(fk_target_fields)
    ):
        return False

    forward = (
        relationship_source.entity == fk_source_entity
        and relationship_target.entity == fk_target_entity
        and relationship_source.fields == tuple(fk_source_fields)
        and relationship_target.fields == tuple(fk_target_fields)
    )
    reverse = (
        relationship_source.entity == fk_target_entity
        and relationship_target.entity == fk_source_entity
        and relationship_source.fields == tuple(fk_target_fields)
        and relationship_target.fields == tuple(fk_source_fields)
    )

    if forward or reverse:
        return True

    # Older specifications stored only the first field of a composite FK.
    # Preserve their FK deletion protection until those records are migrated.
    if (
        len(relationship_source.fields) == 1
        and len(relationship_target.fields) == 1
    ):
        legacy_forward = (
            relationship_source.entity == fk_source_entity
            and relationship_target.entity == fk_target_entity
            and relationship_source.fields[0] == fk_source_fields[0]
            and relationship_target.fields[0] == fk_target_fields[0]
        )
        legacy_reverse = (
            relationship_source.entity == fk_target_entity
            and relationship_target.entity == fk_source_entity
            and relationship_source.fields[0] == fk_target_fields[0]
            and relationship_target.fields[0] == fk_source_fields[0]
        )
        return legacy_forward or legacy_reverse

    return False
