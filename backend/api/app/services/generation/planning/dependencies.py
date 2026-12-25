"""File: dependencies.py

Generation Planning Dependencies

Author:
-------
Ranjoy Sen

Purpose:
--------
Constructs foreign-key and relationship dependencies for generation plans.

Responsibilities:
-----------------
- Parse foreign-key dependency definitions.
- Parse relationship dependency definitions.
- Validate dependency entity and field references.
- Build dependency collections for generation planning.
"""


from __future__ import annotations
from .configuration import _validate_entity_reference, _validate_field_lists
import math
from dataclasses import dataclass
from decimal import Decimal

from app.constants.specification_vocabulary import RELATIONSHIP_PARTICIPATION_MANDATORY
from app.services.shared.validation.field_generation import validate_field_generation
from app.services.shared.dependency.ordering import DependencyCycleError, resolve_dependency_order
from app.services.shared.relationships.endpoint import ForeignKeyMapping, normalize_foreign_key_mappings, parse_relationship_endpoint, resolve_relationship_mapping
from .models import GenerationPlanningError, ForeignKeyDependency, RelationshipDependency, RelationshipGroup, ConstraintDefinition, GenerationEntityPlan, GenerationPlan


def _parse_foreign_key(
    foreign_key: dict,
    entity_names: set[str],
) -> ForeignKeyDependency:
    name = foreign_key.get("name")
    source = foreign_key.get("source")
    target = foreign_key.get("target")

    if not isinstance(name, str) or not name:
        raise GenerationPlanningError(
            "Each FORGE foreign key must have a non-empty name."
        )

    if not isinstance(source, dict) or not isinstance(target, dict):
        raise GenerationPlanningError(
            f"{name}: source and target must be objects."
        )

    source_entity = source.get("entity")
    target_entity = target.get("entity")
    source_fields = source.get("fields")
    target_fields = target.get("fields")

    _validate_entity_reference(
        source_entity,
        entity_names,
        f"{name}: source",
    )
    _validate_entity_reference(
        target_entity,
        entity_names,
        f"{name}: target",
    )
    _validate_field_lists(
        name,
        source_fields,
        target_fields,
    )

    return ForeignKeyDependency(
        foreign_key_name=name,
        parent_entity=target_entity,
        source_fields=tuple(source_fields),
        target_fields=tuple(target_fields),
    )

def _build_foreign_key_dependencies(
    specification: dict,
    entity_names: set[str],
) -> dict[str, tuple[ForeignKeyDependency, ...]]:
    foreign_keys = specification.get("foreign_keys", [])

    if foreign_keys is None:
        foreign_keys = []

    if not isinstance(foreign_keys, list):
        raise GenerationPlanningError(
            "FORGE specification foreign_keys must be a list."
        )

    dependencies: dict[str, list[ForeignKeyDependency]] = {
        entity_name: [] for entity_name in entity_names
    }

    for foreign_key in foreign_keys:
        if not isinstance(foreign_key, dict):
            raise GenerationPlanningError(
                "Each FORGE foreign key must be an object."
            )

        dependency = _parse_foreign_key(
            foreign_key,
            entity_names,
        )

        source_entity = foreign_key["source"]["entity"]
        dependencies[source_entity].append(dependency)

    return {
        entity_name: tuple(entity_dependencies)
        for entity_name, entity_dependencies in dependencies.items()
    }

def _parse_relationship(
    relationship: dict,
    entity_names: set[str],
) -> RelationshipDependency:
    """Parse legacy or composite relationship endpoints."""

    try:
        source = parse_relationship_endpoint(
            relationship.get("source"),
            "source",
        )
        target = parse_relationship_endpoint(
            relationship.get("target"),
            "target",
        )
    except ValueError as exc:
        raise GenerationPlanningError(str(exc)) from exc

    _validate_entity_reference(
        source.entity,
        entity_names,
        "Relationship source",
    )
    _validate_entity_reference(
        target.entity,
        entity_names,
        "Relationship target",
    )

    relationship_type = relationship.get("type")

    if not isinstance(relationship_type, str) or not relationship_type:
        raise GenerationPlanningError(
            "Each relationship must have a type."
        )

    source_participation = relationship.get(
        "source_participation",
        RELATIONSHIP_PARTICIPATION_MANDATORY,
    )
    target_participation = relationship.get(
        "target_participation",
        RELATIONSHIP_PARTICIPATION_MANDATORY,
    )

    return RelationshipDependency(
        source_entity=source.entity,
        source_fields=source.fields,
        target_entity=target.entity,
        target_fields=target.fields,
        relationship_type=relationship_type,
        source_participation=source_participation,
        target_participation=target_participation,
    )

def _build_relationship_dependencies(
    specification: dict,
    entity_names: set[str],
) -> tuple[RelationshipDependency, ...]:
    relationships = specification.get("relationships", [])

    if relationships is None:
        relationships = []

    if not isinstance(relationships, list):
        raise GenerationPlanningError(
            "FORGE specification relationships must be a list."
        )

    result: list[RelationshipDependency] = []

    for relationship in relationships:
        if not isinstance(relationship, dict):
            raise GenerationPlanningError(
                "Each FORGE relationship must be an object."
            )

        result.append(
            _parse_relationship(
                relationship,
                entity_names,
            )
        )

    return tuple(result)
