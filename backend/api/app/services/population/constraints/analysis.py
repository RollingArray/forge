"""Derive structural population constraints from a FORGE specification.

This module analyses specifications. It does not allocate populations or
claim that stochastic relationship generation guarantees cardinality.

Author:
-------
Ranjoy Sen

Purpose:
--------
Orchestrate structural population constraint analysis for FORGE specifications.

Responsibilities:
-----------------
- Validate entity and foreign-key declarations.
- Collect foreign-key dependency records.
- Coordinate identity-capacity analysis.
- Coordinate relationship declaration analysis.
- Derive necessary population constraints.
"""

from __future__ import annotations

from typing import Any

from app.constants import diagnostic_vocabulary as diagnostic_codes
from app.interfaces.constraint_analysis import ConstraintAnalysis
from app.interfaces.foreign_key_dependency import ForeignKeyDependency
from app.interfaces.identity_capacity import IdentityCapacity
from app.interfaces.identity_component import IdentityComponent
from app.interfaces.population_constraint import PopulationConstraint
from app.interfaces.population_definition import PopulationDefinition
from app.interfaces.relationship_analysis import RelationshipAnalysis

from app.models.population_scaling_model import (
    POPULATION_SCALING_VALUES,
    PopulationScaling,
)

from .identity_capacity import analyze_identity_capacities
from .population import derive_population_constraints
from .relationship_analysis import analyze_relationships


def _diagnostic(
    result: ConstraintAnalysis,
    code: str,
    severity: str,
    message: str,
    subject: str,
) -> None:
    result.diagnostics.append({
        "code": code,
        "severity": severity,
        "message": message,
        "subject": subject,
    })




def analyze_specification_constraints(
    specification: dict[str, Any],
) -> ConstraintAnalysis:
    """Analyse populations, foreign keys, identity capacity and relationships.

    A positive child population requires a non-empty parent keyspace for each
    FK. Identity capacities are expressed as products of parent keyspaces and
    finite local identity domains. Relationship cardinality and participation
    remain generation-time checks because FK assignment uses replacement.
    """
    result = ConstraintAnalysis()

    if not isinstance(specification, dict):
        _diagnostic(
            result, diagnostic_codes.DIAGNOSTIC_INVALID_SPECIFICATION, "ERROR",
            "Specification must be an object.", "specification",
        )
        return result

    entities = specification.get("entities")
    if not isinstance(entities, list):
        _diagnostic(
            result, diagnostic_codes.DIAGNOSTIC_INVALID_ENTITIES, "ERROR",
            "Specification entities must be a list.", "entities",
        )
        return result

    if not entities:
        _diagnostic(
            result, diagnostic_codes.DIAGNOSTIC_EMPTY_ENTITIES, "ERROR",
            "Specification must contain at least one entity.",
            "entities",
        )
        return result

    entity_map: dict[str, dict[str, Any]] = {}

    for entity in entities:
        if not isinstance(entity, dict) or not isinstance(entity.get("name"), str):
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_INVALID_ENTITY, "ERROR",
                "Every entity must be an object with a name.", "entities",
            )
            continue

        name = entity["name"]
        if name in entity_map:
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_DUPLICATE_ENTITY, "ERROR",
                f"Entity {name!r} is declared more than once.", name,
            )
            continue

        entity_map[name] = entity
        population = entity.get("population") or {}
        scaling = str(
            population.get("scaling", PopulationScaling.SCALABLE.value)
        ).upper()
        count = population.get("count")

        if count is not None and (
            isinstance(count, bool) or not isinstance(count, int) or count < 0
        ):
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_INVALID_POPULATION_COUNT, "ERROR",
                "Population count must be a non-negative integer or null.", name,
            )

        if scaling not in POPULATION_SCALING_VALUES:
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_SCALING, "ERROR",
                f"Unsupported persisted population scaling mode: {scaling}.", name,
            )

        if scaling == PopulationScaling.FIXED.value and count is None:
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_FIXED_COUNT_MISSING, "ERROR",
                "FIXED population requires an explicit count.", name,
            )

        result.populations.append(PopulationDefinition(name, count, scaling))

    fields_by_entity = {
        name: {
            field["name"]
            for field in entity.get("fields", [])
            if isinstance(field, dict)
            and isinstance(field.get("name"), str)
        }
        for name, entity in entity_map.items()
    }

    foreign_keys = specification.get("foreign_keys", [])
    if not isinstance(foreign_keys, list):
        _diagnostic(
            result, diagnostic_codes.DIAGNOSTIC_INVALID_FOREIGN_KEYS, "ERROR",
            "Foreign keys must be a list.", "foreign_keys",
        )
        foreign_keys = []

    fk_records: list[dict[str, Any]] = []

    for index, fk in enumerate(foreign_keys, start=1):
        subject = (
            str(fk.get("name", f"foreign_key_{index}"))
            if isinstance(fk, dict) else f"foreign_key_{index}"
        )

        if not isinstance(fk, dict):
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_INVALID_FOREIGN_KEY, "ERROR",
                "Foreign key must be an object.", subject,
            )
            continue

        source = fk.get("source")
        target = fk.get("target")

        if not isinstance(source, dict) or not isinstance(target, dict):
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_INVALID_FOREIGN_KEY_ENDPOINT, "ERROR",
                "Foreign key source and target must be objects.", subject,
            )
            continue

        child = source.get("entity")
        parent = target.get("entity")
        child_fields = source.get("fields")
        parent_fields = target.get("fields")

        valid_fields = (
            isinstance(child_fields, list)
            and isinstance(parent_fields, list)
            and bool(child_fields)
            and len(child_fields) == len(parent_fields)
            and all(isinstance(item, str) for item in child_fields + parent_fields)
        )

        if child not in entity_map or parent not in entity_map or not valid_fields:
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_INVALID_FOREIGN_KEY_MAPPING, "ERROR",
                "Foreign key has unknown entities or invalid/mismatched field lists.",
                subject,
            )
            continue

        if child == parent:
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_SELF_REFERENCING_FOREIGN_KEY, "ERROR",
                "Foreign keys must reference a different source and target entity.",
                subject,
            )
            continue

        if (
            len(set(child_fields)) != len(child_fields)
            or len(set(parent_fields)) != len(parent_fields)
        ):
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_DUPLICATE_FOREIGN_KEY_FIELD, "ERROR",
                "Foreign key source and target fields must not contain duplicates.",
                subject,
            )
            continue

        missing_child_fields = (
            set(child_fields) - fields_by_entity[child]
        )
        missing_parent_fields = (
            set(parent_fields) - fields_by_entity[parent]
        )

        if missing_child_fields or missing_parent_fields:
            missing = sorted(
                f"{entity_name}.{field_name}"
                for entity_name, names in (
                    (child, missing_child_fields),
                    (parent, missing_parent_fields),
                )
                for field_name in names
            )
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_FOREIGN_KEY_FIELD_MISSING, "ERROR",
                "Foreign key references unknown fields: "
                + ", ".join(missing) + ".",
                subject,
            )
            continue

        parent_identity = (
            entity_map[parent].get("identity") or {}
        ).get("fields", [])

        if not parent_identity:
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_FOREIGN_KEY_PARENT_IDENTITY_MISSING, "ERROR",
                "Foreign key target entity must define an identity.",
                subject,
            )
            continue

        if parent_fields != parent_identity:
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_FOREIGN_KEY_TARGET_IDENTITY_MISMATCH, "ERROR",
                "Foreign key target fields must exactly match the parent "
                "identity fields in the same order.",
                subject,
            )
            continue

        record = {
            "name": subject,
            "child": child,
            "child_fields": tuple(child_fields),
            "parent": parent,
            "parent_fields": tuple(parent_fields),
        }
        fk_records.append(record)

        result.foreign_key_dependencies.append(
            ForeignKeyDependency(
                subject, child, tuple(child_fields),
                parent, tuple(parent_fields),
            )
        )


    analyze_identity_capacities(entity_map, fk_records, result)

    analyze_relationships(
        specification, entity_map, fields_by_entity, fk_records, result
    )

    derive_population_constraints(result)

    return result
