"""File: parsing.py

Relationship Parsing Utilities

Author:
-------
Ranjoy Sen

Purpose:
--------
Parse and normalize relationship endpoint declarations.

Responsibilities:
-----------------
- Parse legacy endpoint references.
- Parse structured endpoint representations.
- Validate foreign-key mapping structures.
- Preserve ordered composite field mappings.
"""

from typing import Any

from app.services.shared.relationships.models import (
    ForeignKeyMapping,
    RelationshipEndpoint,
)



def parse_relationship_endpoint(
    value: Any,
    role: str,
) -> RelationshipEndpoint:
    """Parse a legacy or structured relationship endpoint."""

    if isinstance(value, str):
        reference = value.strip()

        if reference.count(".") != 1:
            raise ValueError(
                f"Relationship {role} must use ENTITY.FIELD notation."
            )

        entity, field = reference.split(".", 1)
        entity = entity.strip()
        field = field.strip()

        if not entity or not field:
            raise ValueError(
                f"Relationship {role} must identify a non-empty entity "
                "and field."
            )

        return RelationshipEndpoint(
            entity=entity,
            fields=(field,),
        )

    if isinstance(value, dict):
        entity = value.get("entity")
        fields = value.get("fields")

        if not isinstance(entity, str) or not entity.strip():
            raise ValueError(
                f"Relationship {role} endpoint must define a non-empty entity."
            )

        if not isinstance(fields, list) or not fields:
            raise ValueError(
                f"Relationship {role} endpoint must define a non-empty "
                "fields list."
            )

        normalized_fields: list[str] = []

        for field in fields:
            if not isinstance(field, str) or not field.strip():
                raise ValueError(
                    f"Relationship {role} endpoint fields must be "
                    "non-empty strings."
                )

            normalized_fields.append(field.strip())

        if len(normalized_fields) != len(set(normalized_fields)):
            raise ValueError(
                f"Relationship {role} endpoint contains duplicate fields."
            )

        return RelationshipEndpoint(
            entity=entity.strip(),
            fields=tuple(normalized_fields),
        )

    raise ValueError(
        f"Relationship {role} endpoint must be a string or an object "
        "containing entity and fields."
    )


def normalize_foreign_key_mappings(
    foreign_keys: Any,
) -> tuple[ForeignKeyMapping, ...]:
    """Normalize raw specification FK declarations.

    This function validates the mapping structure and ordered field lists.
    Entity and field existence, identity compatibility, and other
    specification-level rules remain the responsibility of their existing
    validators.
    """

    if foreign_keys is None:
        return ()

    if not isinstance(foreign_keys, list):
        raise ValueError("Foreign keys must be a list.")

    mappings: list[ForeignKeyMapping] = []

    for index, foreign_key in enumerate(foreign_keys, start=1):
        label = f"foreign_key_{index}"

        if not isinstance(foreign_key, dict):
            raise ValueError(f"{label} must be an object.")

        name = foreign_key.get("name", label)
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{label} must have a non-empty name.")

        source = foreign_key.get("source")
        target = foreign_key.get("target")

        if not isinstance(source, dict) or not isinstance(target, dict):
            raise ValueError(
                f"Foreign key {name!r} source and target must be objects."
            )

        child_entity = source.get("entity")
        parent_entity = target.get("entity")
        child_fields = source.get("fields")
        parent_fields = target.get("fields")

        if (
            not isinstance(child_entity, str)
            or not child_entity.strip()
            or not isinstance(parent_entity, str)
            or not parent_entity.strip()
        ):
            raise ValueError(
                f"Foreign key {name!r} must identify non-empty source "
                "and target entities."
            )

        if (
            not isinstance(child_fields, list)
            or not isinstance(parent_fields, list)
            or not child_fields
            or len(child_fields) != len(parent_fields)
        ):
            raise ValueError(
                f"Foreign key {name!r} must have non-empty, equally sized "
                "source and target field lists."
            )

        if any(
            not isinstance(field, str) or not field.strip()
            for field in child_fields + parent_fields
        ):
            raise ValueError(
                f"Foreign key {name!r} fields must be non-empty strings."
            )

        normalized_child_fields = tuple(
            field.strip() for field in child_fields
        )
        normalized_parent_fields = tuple(
            field.strip() for field in parent_fields
        )

        if (
            len(set(normalized_child_fields)) != len(normalized_child_fields)
            or len(set(normalized_parent_fields)) != len(normalized_parent_fields)
        ):
            raise ValueError(
                f"Foreign key {name!r} contains duplicate fields."
            )

        mappings.append(
            ForeignKeyMapping(
                name=name.strip(),
                child_entity=child_entity.strip(),
                child_fields=normalized_child_fields,
                parent_entity=parent_entity.strip(),
                parent_fields=normalized_parent_fields,
            )
        )

    return tuple(mappings)
