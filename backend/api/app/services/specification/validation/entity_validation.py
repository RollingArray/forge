"""
Entity Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate canonical entity structures and identity definitions.

Responsibilities:
-----------------
- Validate entity names and field collections.
- Detect invalid and duplicate field definitions.
- Validate identity definitions and identity field references.
- Produce entity validation findings.
"""

from typing import Any


def validate_entity(
    entity: dict[str, Any],
    entity_names: set[str],
    fields_by_entity: dict[str, set[str]],
    add,
) -> None:
    raw_name = entity.get("name")
    name = raw_name.strip() if isinstance(raw_name, str) else ""

    if not name:
        add(
            "error",
            "Entity",
            "Invalid entity name",
            "Entity name must be a non-empty string.",
        )
        return

    fields = entity.get("fields", [])
    field_names: set[str] = set()
    valid = True

    if not isinstance(fields, list):
        add(
            "error",
            "Entity",
            "Invalid field collection",
            f"Entity '{name}' fields must be a list.",
            name,
        )
        fields = []
        valid = False

    for index, field in enumerate(fields, start=1):
        if not isinstance(field, dict):
            add(
                "error",
                "Entity",
                "Invalid field definition",
                f"Field entry {index} in entity '{name}' must be an object.",
                name,
            )
            valid = False
            continue

        raw_field_name = field.get("name")
        field_name = (
            raw_field_name.strip()
            if isinstance(raw_field_name, str)
            else ""
        )

        if not field_name:
            valid = False
            add(
                "error",
                "Entity",
                "Invalid field name",
                f"Entity '{name}' contains a field without a non-empty string name.",
                name,
            )
            continue

        if field_name in field_names:
            valid = False
            add(
                "error",
                "Entity",
                "Duplicate field name",
                f"Field '{field_name}' is defined more than once.",
                name,
                field_name,
            )

        field_names.add(field_name)

        if not str(field.get("type", "")).strip():
            valid = False
            add(
                "error",
                "Entity",
                "Field type is missing",
                f"Field '{field_name}' does not define a type.",
                name,
                field_name,
            )

    fields_by_entity[name] = field_names

    identity = entity.get("identity")
    if identity is None:
        identity_fields: list[str] = []
        identity_missing = True
    elif not isinstance(identity, dict):
        valid = False
        identity_fields = []
        identity_missing = False
        add(
            "error",
            "Entity",
            "Invalid identity definition",
            f"Entity '{name}' identity must be an object containing a fields list.",
            name,
        )
    else:
        raw_identity_fields = identity.get("fields", [])
        identity_missing = isinstance(raw_identity_fields, list) and not raw_identity_fields
        if not isinstance(raw_identity_fields, list):
            valid = False
            identity_fields = []
            add(
                "error",
                "Entity",
                "Invalid identity fields",
                f"Entity '{name}' identity.fields must be a list of field names.",
                name,
            )
        else:
            identity_fields = [
                item for item in raw_identity_fields
                if isinstance(item, str) and item.strip()
            ]
            if len(identity_fields) != len(raw_identity_fields):
                valid = False
                add(
                    "error",
                    "Entity",
                    "Invalid identity field",
                    f"Entity '{name}' identity fields must be non-empty strings.",
                    name,
                )

    if identity_missing:
        valid = False
        add(
            "error",
            "Entity",
            "Identity definition is missing",
            f"Entity '{name}' does not define an identity field.",
            name,
        )
    elif identity_fields:
        if len(identity_fields) != len(set(identity_fields)):
            valid = False
            add(
                "error",
                "Entity",
                "Duplicate identity field",
                f"Entity '{name}' identity contains duplicate fields.",
                name,
            )

        for identity_field in identity_fields:
            if identity_field not in field_names:
                valid = False
                add(
                    "error",
                    "Entity",
                    "Identity field is missing",
                    f"Identity field '{identity_field}' is not defined on '{name}'.",
                    name,
                    identity_field,
                )

    if valid:
        add(
            "passed",
            "Entity",
            "Entity structure is valid",
            f"{len(fields)} fields and {len(identity_fields)} identity field(s) are defined.",
            name,
        )
