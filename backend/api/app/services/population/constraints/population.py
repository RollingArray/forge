"""Derive necessary population constraints from analysis results.

Author:
-------
Ranjoy Sen

Purpose:
--------
Derive necessary population inequalities and keyspace constraints from analysis results.

Responsibilities:
-----------------
- Derive parent keyspace requirements for positive child populations.
- Derive finite identity-capacity limits.
- Derive mandatory parent participation inequalities.
- Derive one-to-one child population upper bounds.
"""

from __future__ import annotations

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RELATIONSHIP_TYPE_ONE_TO_ONE,
)
from app.models.relationship_resolution_status_model import RelationshipResolutionStatus

from .models import ConstraintAnalysis, PopulationConstraint


def derive_population_constraints(result: ConstraintAnalysis) -> None:
    """Derive necessary population inequalities and keyspace constraints."""
    # Every positive child population requires a non-empty keyspace
    # for each referenced parent.
    for dependency in result.foreign_key_dependencies:
        result.population_constraints.append(PopulationConstraint(
            kind="PARENT_REQUIRED_FOR_POSITIVE_CHILD",
            entity=dependency.child_entity,
            related_entities=(dependency.parent_entity,),
            relationship=dependency.name,
            reason=(
                f"A positive {dependency.child_entity} population requires "
                f"at least one {dependency.parent_entity} identity key."
            ),
        ))

    # Derive finite identity limits. An unbounded local identity component
    # removes the finite upper bound, but FK parent requirements still apply.
    for capacity in result.identity_capacities:
        if not capacity.supported or capacity.unbounded:
            continue

        result.population_constraints.append(PopulationConstraint(
            kind="IDENTITY_CAPACITY",
            entity=capacity.entity,
            related_entities=capacity.parent_entities,
            multiplier=capacity.finite_multiplier,
            reason=(
                f"{capacity.entity} identity capacity is limited by "
                f"its finite local multiplier ({capacity.finite_multiplier}) "
                "and parent keyspaces."
            ),
        ))

    # Derive necessary relationship inequalities using the resolved
    # child/parent direction from GenerationValidator-compatible mapping.
    for relationship in result.relationships:
        if relationship.status != RelationshipResolutionStatus.MAPPED:
            continue

        parent_participation = (
            relationship.target_participation
            if relationship.fk_direction == "FORWARD"
            else relationship.source_participation
        )

        if parent_participation == RELATIONSHIP_PARTICIPATION_MANDATORY:
            result.population_constraints.append(PopulationConstraint(
                kind="CHILD_AT_LEAST_PARENT",
                entity=relationship.child_entity,
                related_entities=(relationship.parent_entity,),
                relationship=(
                    f"{relationship.source} -> {relationship.target}"
                ),
                reason=(
                    "Mandatory parent participation requires every parent "
                    "record to have at least one child record."
                ),
            ))

        if relationship.relationship_type == RELATIONSHIP_TYPE_ONE_TO_ONE:
            result.population_constraints.append(PopulationConstraint(
                kind="CHILD_AT_MOST_PARENT",
                entity=relationship.child_entity,
                related_entities=(relationship.parent_entity,),
                relationship=(
                    f"{relationship.source} -> {relationship.target}"
                ),
                reason=(
                    "ONE_TO_ONE cardinality requires unique child references "
                    "to parent identity values."
                ),
            ))

