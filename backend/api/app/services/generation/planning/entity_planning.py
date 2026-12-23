"""File: entity_planning.py

Generation Entity Planning

Author:
-------
Ranjoy Sen

Purpose:
--------
Constructs entity-level generation plans and population targets.

Responsibilities:
-----------------
- Resolve and validate entity population counts.
- Construct entity planning records.
- Preserve configured population targets.
- Associate entity plans with their dependencies.
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from decimal import Decimal
from app.services.shared.validation.field_generation import validate_field_generation
from app.services.shared.dependency.ordering import DependencyCycleError, resolve_dependency_order
from app.services.shared.relationships.endpoint import ForeignKeyMapping, normalize_foreign_key_mappings, parse_relationship_endpoint, resolve_relationship_mapping
from .models import GenerationPlanningError, ForeignKeyDependency, RelationshipDependency, RelationshipGroup, ConstraintDefinition, GenerationEntityPlan, GenerationPlan


def _get_population_count(
    entity_name: str,
    entity: dict,
) -> int:
    population = entity.get("population")

    if not isinstance(population, dict):
        raise GenerationPlanningError(
            f"{entity_name}: population must be an object."
        )

    target_rows = population.get("count")

    if (
        not isinstance(target_rows, int)
        or isinstance(target_rows, bool)
        or target_rows < 0
    ):
        raise GenerationPlanningError(
            f"{entity_name}: population.count must be "
            "a non-negative integer."
        )

    return target_rows

def _build_entity_plans(
    entities: list,
    dependencies: dict[str, tuple[ForeignKeyDependency, ...]],
) -> tuple[GenerationEntityPlan, ...]:
    plans: list[GenerationEntityPlan] = []

    for entity in entities:
        if not isinstance(entity, dict):
            raise GenerationPlanningError(
                "Each FORGE entity must be an object."
            )

        entity_name = entity.get("name")

        if not isinstance(entity_name, str) or not entity_name:
            raise GenerationPlanningError(
                "Each FORGE entity must have a non-empty name."
            )

        plans.append(
            GenerationEntityPlan(
                entity_name=entity_name,
                target_rows=_get_population_count(
                    entity_name,
                    entity,
                ),
                dependencies=dependencies.get(
                    entity_name,
                    (),
                ),
            )
        )

    return tuple(plans)
