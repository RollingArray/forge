"""File: relationships.py

Generation Planning Relationships

Author:
-------
Ranjoy Sen

Purpose:
--------
Constructs relationship groups and generation constraints.

Responsibilities:
-----------------
- Build relationship groups from configured mappings.
- Parse and validate constraint definitions.
- Construct normalized generation constraints.
- Preserve relationship mapping semantics in planning.
"""


from __future__ import annotations
from .configuration import _validate_entity_reference
import math
from dataclasses import dataclass
from decimal import Decimal
from app.services.shared.validation.field_generation import validate_field_generation
from app.services.shared.dependency.ordering import DependencyCycleError, resolve_dependency_order
from app.services.shared.relationships.endpoint import ForeignKeyMapping, normalize_foreign_key_mappings, parse_relationship_endpoint, resolve_relationship_mapping
from .models import GenerationPlanningError, ForeignKeyDependency, RelationshipDependency, RelationshipGroup, ConstraintDefinition, GenerationEntityPlan, GenerationPlan


def _build_relationship_groups(
    relationships: tuple[RelationshipDependency, ...],
    foreign_keys: tuple[ForeignKeyMapping, ...],
) -> tuple[RelationshipGroup, ...]:
    """Resolve each declaration independently without merging field mappings."""

    result: list[RelationshipGroup] = []

    for relationship in relationships:
        declaration = {
            "source": {
                "entity": relationship.source_entity,
                "fields": list(relationship.source_fields),
            },
            "target": {
                "entity": relationship.target_entity,
                "fields": list(relationship.target_fields),
            },
            "type": relationship.relationship_type,
            "source_participation": relationship.source_participation,
            "target_participation": relationship.target_participation,
        }

        resolution = resolve_relationship_mapping(
            declaration,
            foreign_keys,
        )

        mapping = resolution.foreign_key
        mapped = resolution.status == "MAPPED" and mapping is not None

        if mapped:
            assert mapping is not None
            if resolution.direction == "FORWARD":
                child_participation = relationship.source_participation
                parent_participation = relationship.target_participation
            else:
                child_participation = relationship.target_participation
                parent_participation = relationship.source_participation

            parent_entity = mapping.parent_entity
            child_entity = mapping.child_entity
            parent_fields = mapping.parent_fields
            child_fields = mapping.child_fields
            foreign_key_name = mapping.name
        else:
            # Keep the declaration visible to quality reporting, but do not
            # present its endpoints as a resolved FK mapping.
            parent_entity = relationship.source_entity
            child_entity = relationship.target_entity
            parent_fields = relationship.source_fields
            child_fields = relationship.target_fields
            parent_participation = relationship.source_participation
            child_participation = relationship.target_participation
            foreign_key_name = None

        result.append(
            RelationshipGroup(
                parent_entity=parent_entity,
                child_entity=child_entity,
                parent_fields=parent_fields,
                child_fields=child_fields,
                relationship_type=relationship.relationship_type,
                parent_participation=parent_participation,
                child_participation=child_participation,
                source_entity=relationship.source_entity,
                source_fields=relationship.source_fields,
                target_entity=relationship.target_entity,
                target_fields=relationship.target_fields,
                source_participation=relationship.source_participation,
                target_participation=relationship.target_participation,
                resolution_status=resolution.status,
                foreign_key_name=foreign_key_name,
                direction=resolution.direction,
                resolution_reason=resolution.reason,
            )
        )

    return tuple(result)

def _parse_constraint(
    constraint: dict,
    entity_names: set[str],
    field_types_by_entity: dict[str, dict[str, str]],
) -> ConstraintDefinition:
    entity = constraint.get("entity")
    field = constraint.get("field")
    operator = constraint.get("operator")

    if not isinstance(entity, str) or not entity:
        raise GenerationPlanningError(
            "Each constraint must have a non-empty entity."
        )

    _validate_entity_reference(
        entity,
        entity_names,
        "Constraint",
    )

    if not isinstance(field, str) or not field:
        raise GenerationPlanningError(
            f"{entity}: constraint field must be non-empty."
        )

    if not isinstance(operator, str) or not operator:
        raise GenerationPlanningError(
            f"{entity}.{field}: constraint operator must be non-empty."
        )

    if "value" not in constraint:
        raise GenerationPlanningError(
            f"{entity}.{field}: constraint must contain a value."
        )

    field_type = field_types_by_entity.get(entity, {}).get(field)
    supported_operators = {
        "INTEGER": {">", ">=", "<", "<="},
        "DECIMAL": {">", ">=", "<", "<="},
        "STRING": {"==", "!="},
        "CATEGORICAL": {"==", "!="},
    }
    if field_type is None:
        raise GenerationPlanningError(
            f"{entity}.{field}: constraint field was not found."
        )
    if operator not in supported_operators.get(field_type, set()):
        raise GenerationPlanningError(
            f"{entity}.{field}: operator {operator!r} is not supported "
            f"for {field_type} fields."
        )

    value = constraint["value"]
    if field_type == "DECIMAL":
        try:
            if not isinstance(value, str):
                raise ValueError("DECIMAL comparison values must be strings.")
            number = Decimal(value)
            if not number.is_finite():
                raise ValueError("Value must be finite.")
        except (ArithmeticError, TypeError, ValueError) as exc:
            raise GenerationPlanningError(
                f"{entity}.{field}: comparison value must be a valid "
                f"{field_type.lower()}."
            ) from exc

    elif field_type == "INTEGER":
        try:
            if isinstance(value, bool):
                raise ValueError("Boolean values are not numeric.")
            number = float(value)
            if not math.isfinite(number):
                raise ValueError("Value must be finite.")
            if not number.is_integer():
                raise ValueError("Value must be an integer.")
        except (TypeError, ValueError, OverflowError) as exc:
            raise GenerationPlanningError(
                f"{entity}.{field}: comparison value must be a valid "
                f"{field_type.lower()}."
            ) from exc

    return ConstraintDefinition(
        entity=entity,
        field=field,
        operator=operator,
        value=value,
    )

def _build_constraints(
    specification: dict,
    entity_names: set[str],
    field_types_by_entity: dict[str, dict[str, str]],
) -> tuple[ConstraintDefinition, ...]:
    constraints = specification.get("constraints", [])

    if constraints is None:
        constraints = []

    if not isinstance(constraints, list):
        raise GenerationPlanningError(
            "FORGE specification constraints must be a list."
        )

    result: list[ConstraintDefinition] = []

    for constraint in constraints:
        if not isinstance(constraint, dict):
            raise GenerationPlanningError(
                "Each FORGE constraint must be an object."
            )

        result.append(
            _parse_constraint(
                constraint,
                entity_names,
                field_types_by_entity,
            )
        )

    return tuple(result)
