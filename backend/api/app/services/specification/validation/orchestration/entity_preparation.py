"""
Specification Entity Preparation

Author:
-------
Ranjoy Sen

Purpose:
--------
Prepare entity and field information for specification validation.

Responsibilities:
-----------------
- Identify foreign-key source fields.
- Validate entity names and field definitions.
- Validate field generation configuration.
- Build entity field and field-type lookup structures.
"""

from app.services.shared.validation.field_generation import validate_field_generation


def prepare_entity_validation(self, specification, entities, add):
    foreign_key_source_fields: set[tuple[str, str]] = set()
    foreign_keys = specification.get("foreign_keys", [])
    if isinstance(foreign_keys, list):
        for foreign_key in foreign_keys:
            if not isinstance(foreign_key, dict):
                continue
            source = foreign_key.get("source")
            if not isinstance(source, dict):
                continue
            source_entity = source.get("entity")
            source_fields = source.get("fields")
            if isinstance(source_entity, str) and isinstance(source_fields, list):
                foreign_key_source_fields.update(
                    (source_entity.strip(), field_name)
                    for field_name in source_fields
                    if isinstance(field_name, str)
                )

    entity_names: set[str] = set()

    for entity in entities:
        raw_name = entity.get("name")
        name = raw_name.strip() if isinstance(raw_name, str) else ""

        if not name:
            add(
                "error",
                "Entity",
                "Invalid entity name",
                "Every entity must have a non-empty string name.",
            )
            continue

        if name in entity_names:
            add(
                "error",
                "Entity",
                "Duplicate entity name",
                f"Entity '{name}' is defined more than once.",
                name,
            )

        entity_names.add(name)

    fields_by_entity: dict[str, set[str]] = {}
    field_types_by_entity: dict[str, dict[str, str]] = {}

    for entity in entities:
        raw_entity_name = entity.get("name")
        if not isinstance(raw_entity_name, str) or not raw_entity_name.strip():
            continue

        self._validate_entity(
            entity=entity,
            entity_names=entity_names,
            fields_by_entity=fields_by_entity,
            add=add,
        )

        raw_entity_name = entity.get("name")
        entity_name = (
            raw_entity_name.strip()
            if isinstance(raw_entity_name, str)
            else ""
        )
        fields = entity.get("fields", [])

        if entity_name and isinstance(fields, list):
            for field_definition in fields:
                if not isinstance(field_definition, dict):
                    continue

                raw_field_name = field_definition.get("name")
                field_name = (
                    raw_field_name.strip()
                    if isinstance(raw_field_name, str)
                    else ""
                )
                field_type = field_definition.get("type")

                supported_field_types = {
                    "IDENTIFIER",
                    "STRING",
                    "INTEGER",
                    "DECIMAL",
                    "BOOLEAN",
                    "CATEGORICAL",
                }

                # Missing types are reported by entity validation.
                if field_type is None or (
                    isinstance(field_type, str) and not field_type.strip()
                ):
                    continue

                if (
                    not isinstance(field_type, str)
                    or field_type not in supported_field_types
                ):
                    add(
                        "error",
                        "Entity",
                        "Unsupported field type",
                        (
                            f"Field '{field_name or 'Unnamed'}' uses "
                            f"unsupported type {field_type!r}. Supported "
                            "types are IDENTIFIER, STRING, INTEGER, "
                            "DECIMAL, BOOLEAN and CATEGORICAL."
                        ),
                        entity_name,
                        field_name or None,
                    )
                    continue

                is_fk_source = (
                    entity_name,
                    field_name,
                ) in foreign_key_source_fields

                for error in validate_field_generation(
                    field_definition,
                    require_generation=not is_fk_source,
                ):
                    add(
                        "error",
                        "Generation",
                        "Invalid field generation configuration",
                        error,
                        entity_name,
                        field_name or None,
                    )

        if entity_name:
            safe_fields = entity.get("fields", [])
            if not isinstance(safe_fields, list):
                safe_fields = []
            field_types_by_entity[entity_name] = {
                field["name"].strip(): field["type"].strip().upper()
                for field in safe_fields
                if isinstance(field, dict)
                and isinstance(field.get("name"), str)
                and field["name"].strip()
                and isinstance(field.get("type"), str)
            }
    return (entity_names, fields_by_entity, field_types_by_entity)
