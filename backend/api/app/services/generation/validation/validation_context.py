"""
File: validation_context.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Builds lookup structures used during generation validation.

Responsibilities:
-----------------
- Index declared entities by name.
- Build field-type mappings for generated rows.
- Provide consistent validation lookup structures.
"""
from __future__ import annotations

from typing import Any


def build_validation_context(
    entities: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    entity_map = {
        entity["name"]: entity
        for entity in entities
    }

    field_types = {
        entity["name"]: {
            field["name"]: field.get("type")
            for field in entity.get("fields", [])
        }
        for entity in entities
    }

    return entity_map, field_types
