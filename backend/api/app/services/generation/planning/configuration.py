"""File: configuration.py

Generation Planning Configuration

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates generation planning configuration and entity references.

Responsibilities:
-----------------
- Validate field-generation configuration before planning.
- Resolve and validate entity references.
- Validate configured field lists and entity presence.
- Reject unsupported or malformed generation settings.
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from decimal import Decimal
from app.services.shared.validation.field_generation import validate_field_generation
from app.services.shared.dependency.ordering import DependencyCycleError, resolve_dependency_order
from app.services.shared.relationships.endpoint import ForeignKeyMapping, normalize_foreign_key_mappings, parse_relationship_endpoint, resolve_relationship_mapping
from .models import GenerationPlanningError, ForeignKeyDependency, RelationshipDependency, RelationshipGroup, ConstraintDefinition, GenerationEntityPlan, GenerationPlan


def _validate_generation_configuration(
    specification: dict,
    entities: list,
) -> None:
    """Reject unsupported or malformed field-generation configurations."""

    foreign_key_fields: set[tuple[str, str]] = set()
    foreign_keys = specification.get("foreign_keys", [])

    if foreign_keys is None:
        foreign_keys = []

    if isinstance(foreign_keys, list):
        for foreign_key in foreign_keys:
            if not isinstance(foreign_key, dict):
                continue
            source = foreign_key.get("source")
            if not isinstance(source, dict):
                continue
            entity_name = source.get("entity")
            fields = source.get("fields")
            if isinstance(entity_name, str) and isinstance(fields, list):
                foreign_key_fields.update(
                    (entity_name, field_name)
                    for field_name in fields
                    if isinstance(field_name, str)
                )

    def fail(entity_name: str, field_name: str, reason: str) -> None:
        raise GenerationPlanningError(
            f"Invalid generation configuration for "
            f"{entity_name}.{field_name}: {reason}"
        )

    def finite_number(value: object) -> Decimal | None:
        if isinstance(value, bool) or value is None:
            return None
        try:
            result = Decimal(str(value))
        except (ArithmeticError, TypeError, ValueError):
            return None
        return result if result.is_finite() else None

    for entity in entities:
        if not isinstance(entity, dict):
            continue
        entity_name = entity.get("name", "<unknown>")
        fields = entity.get("fields", [])
        if not isinstance(fields, list):
            fail(entity_name, "<fields>", "fields must be a list.")

        field_names: list[str] = []
        for field in fields:
            if not isinstance(field, dict):
                fail(entity_name, "<unknown>", "each field must be an object.")
            name = field.get("name")
            if not isinstance(name, str) or not name.strip():
                fail(entity_name, "<unknown>", "field name must be non-empty.")
            field_names.append(name)

        if len(field_names) != len(set(field_names)):
            fail(entity_name, "<fields>", "field names must be unique.")

        entity_identity = entity.get("identity")
        if entity_identity is not None:
            if not isinstance(entity_identity, dict):
                fail(entity_name, "<identity>", "identity must be an object.")

            if "fields" in entity_identity:
                identity_fields = entity_identity["fields"]
                if (
                    not isinstance(identity_fields, list)
                    or not identity_fields
                ):
                    fail(
                        entity_name, "<identity>",
                        "identity.fields must be a non-empty list.",
                    )

                if any(
                    not isinstance(name, str) or not name.strip()
                    for name in identity_fields
                ):
                    fail(
                        entity_name, "<identity>",
                        "identity.fields must contain non-empty field names.",
                    )

                if len(identity_fields) != len(set(identity_fields)):
                    fail(
                        entity_name, "<identity>",
                        "identity.fields must contain unique field names.",
                    )

                unknown_fields = [
                    name for name in identity_fields
                    if name not in field_names
                ]
                if unknown_fields:
                    fail(
                        entity_name, "<identity>",
                        "identity.fields references unknown field(s): "
                        + ", ".join(unknown_fields),
                    )

        for field in fields:
            if not isinstance(field, dict):
                fail(entity_name, "<unknown>", "each field must be an object.")

            field_name = field.get("name")
            if not isinstance(field_name, str) or not field_name.strip():
                fail(entity_name, "<unknown>", "field name must be non-empty.")

            field_type = field.get("type")
            if field_type not in {
                "IDENTIFIER", "STRING", "INTEGER",
                "DECIMAL", "BOOLEAN", "CATEGORICAL",
            }:
                fail(entity_name, field_name, f"unsupported field type {field_type!r}.")

            is_fk_source = (
                entity_name,
                field_name,
            ) in foreign_key_fields

            errors = validate_field_generation(
                field,
                require_generation=not is_fk_source,
            )
            if errors:
                fail(entity_name, field_name, errors[0])

def _get_entity_names(entities: list) -> set[str]:
    return {
        entity.get("name")
        for entity in entities
        if isinstance(entity, dict)
        and isinstance(entity.get("name"), str)
    }

def _require_entities(specification: dict) -> list:
    entities = specification.get("entities")

    if not isinstance(entities, list):
        raise GenerationPlanningError(
            "FORGE specification must contain an entities list."
        )

    return entities

def _validate_entity_reference(
    entity_name: object,
    entity_names: set[str],
    context: str,
) -> None:
    if entity_name not in entity_names:
        raise GenerationPlanningError(
            f"{context}: entity '{entity_name}' does not exist."
        )

def _validate_field_lists(
    name: str,
    source_fields: object,
    target_fields: object,
) -> None:
    if not isinstance(source_fields, list) or not source_fields:
        raise GenerationPlanningError(
            f"{name}: source.fields must be a non-empty list."
        )

    if not isinstance(target_fields, list) or not target_fields:
        raise GenerationPlanningError(
            f"{name}: target.fields must be a non-empty list."
        )

    if len(source_fields) != len(target_fields):
        raise GenerationPlanningError(
            f"{name}: source and target field counts must match."
        )
