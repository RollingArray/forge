"""Executor Relationship Mapping

Author:
-------
Ranjoy Sen

Purpose:
--------
Builds entity-specific relationship mappings from a generation plan.

Responsibilities:
-----------------
- Select mandatory parent relationship mappings.
- Select mapped one-to-one relationship constraints.
- Preserve relationship participation and direction semantics.
"""

from __future__ import annotations

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RELATIONSHIP_TYPE_ONE_TO_MANY,
    RELATIONSHIP_TYPE_ONE_TO_ONE,
)
from app.models.relationship_resolution_status_model import RelationshipResolutionStatus

from app.services.generation.planning.planner import GenerationPlan


def build_entity_relationships(
    *,
    plan: GenerationPlan,
    entity_name: str,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Return mandatory and one-to-one relationships for an entity."""

    mandatory_relationships = [
        {
            "child_fields": group.child_fields,
            "parent_entity": group.parent_entity,
            "parent_fields": group.parent_fields,
        }
        for group in plan.relationship_groups
        if group.child_entity == entity_name
        and group.resolution_status == RelationshipResolutionStatus.MAPPED
        and group.relationship_type.upper() in {
            RELATIONSHIP_TYPE_ONE_TO_MANY,
            RELATIONSHIP_TYPE_ONE_TO_ONE,
        }
        and group.parent_participation.upper() == RELATIONSHIP_PARTICIPATION_MANDATORY
    ]

    one_to_one_relationships = [
        {
            "child_fields": group.child_fields,
            "parent_entity": group.parent_entity,
            "parent_fields": group.parent_fields,
            "parent_participation": group.parent_participation,
        }
        for group in plan.relationship_groups
        if group.child_entity == entity_name
        and group.resolution_status == RelationshipResolutionStatus.MAPPED
        and group.relationship_type.upper() == RELATIONSHIP_TYPE_ONE_TO_ONE
    ]

    return mandatory_relationships, one_to_one_relationships
