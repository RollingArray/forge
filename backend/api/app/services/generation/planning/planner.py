"""File: planner.py

Generation Planner Facade

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides the backward-compatible facade for deterministic generation planning.

Responsibilities:
-----------------
- Expose public generation planning types.
- Preserve the GenerationPlanner public interface.
- Delegate planning operations to focused modules.
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from decimal import Decimal
from app.services.shared.validation.field_generation import validate_field_generation
from app.services.shared.dependency.ordering import DependencyCycleError, resolve_dependency_order
from app.services.shared.relationships.endpoint import ForeignKeyMapping, normalize_foreign_key_mappings, parse_relationship_endpoint, resolve_relationship_mapping


from .models import GenerationPlanningError, ForeignKeyDependency, RelationshipDependency, RelationshipGroup, ConstraintDefinition, GenerationEntityPlan, GenerationPlan
from .configuration import _validate_generation_configuration, _get_entity_names, _require_entities, _validate_entity_reference, _validate_field_lists
from .dependencies import _parse_foreign_key, _build_foreign_key_dependencies, _parse_relationship, _build_relationship_dependencies
from .relationships import _build_relationship_groups, _parse_constraint, _build_constraints
from .entity_planning import _get_population_count, _build_entity_plans


class GenerationPlanner:
    """Build a deterministic, semantics-preserving generation plan."""

    def validate_generation_configuration(
        self,
        specification: dict,
    ) -> None:
        """Validate field-generation settings without requiring populations."""

        entities = _require_entities(specification)
        _validate_generation_configuration(specification, entities)

    def build(
        self,
        specification: dict,
    ) -> GenerationPlan:
        """Build the complete generation plan without generating data."""

        entities = _require_entities(specification)
        entity_names = _get_entity_names(entities)

        _validate_generation_configuration(specification, entities)

        dependencies = _build_foreign_key_dependencies(
            specification,
            entity_names,
        )

        relationships = _build_relationship_dependencies(
            specification,
            entity_names,
        )

        try:
            canonical_foreign_keys = normalize_foreign_key_mappings(
                specification.get("foreign_keys", [])
            )
        except ValueError as exc:
            raise GenerationPlanningError(str(exc)) from exc

        relationship_groups = _build_relationship_groups(
            relationships,
            canonical_foreign_keys,
        )

        field_types_by_entity = {
            entity["name"]: {
                field["name"]: str(field.get("type", "")).strip().upper()
                for field in entity.get("fields", [])
                if isinstance(field, dict)
                and isinstance(field.get("name"), str)
            }
            for entity in entities
            if isinstance(entity, dict)
            and isinstance(entity.get("name"), str)
        }

        constraints = _build_constraints(
            specification,
            entity_names,
            field_types_by_entity,
        )

        entity_plans = _build_entity_plans(
            entities,
            dependencies,
        )

        plan = GenerationPlan(
            entities=entity_plans,
            relationships=relationships,
            relationship_groups=relationship_groups,
            constraints=constraints,
        )

        # Resolve dependencies during planning so cycles fail
        # before generation begins.
        plan.generation_order

        return plan
