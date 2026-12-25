"""Entity Relationship Preparation

Author:
-------
Ranjoy Sen

Purpose:
--------
Prepares mandatory and ONE_TO_ONE relationship assignments before entity generation.

Responsibilities:
-----------------
- Resolve relationship assignments for the target entity and row count.
- Use the generation context to access parent identity key spaces.
- Prepare assignment data for downstream identity allocation.
- Report invalid relationship preparation through the configured error type."""

from typing import Any

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RELATIONSHIP_PARTICIPATION_OPTIONAL,
    RELATIONSHIP_PARTICIPATION_VALUES,
)

from app.services.generation.engine.context import GenerationContext


def prepare_relationship_assignments(
    *,
    entity_name: str,
    target_rows: int,
    identity_fields: tuple[str, ...],
    foreign_keys: list[dict[str, Any]],
    context: GenerationContext,
    mandatory_relationships: list[dict[str, Any]] | None,
    one_to_one_relationships: list[dict[str, Any]] | None,
    error_type: type[Exception],
) -> tuple[
    list[tuple[tuple[str, ...], list[tuple[Any, ...]]]],
    list[tuple[tuple[str, ...], list[tuple[Any, ...]]]],
]:
    EntityGenerationError = error_type

    mandatory_assignments: list[
        tuple[tuple[str, ...], list[tuple[Any, ...]]]
    ] = []

    seen_mandatory_mappings: set[
        tuple[tuple[str, ...], str, tuple[str, ...]]
    ] = set()

    for relationship in mandatory_relationships or []:
        child_fields = tuple(relationship["child_fields"])
        parent_entity = relationship["parent_entity"]
        parent_fields = tuple(relationship["parent_fields"])

        if not child_fields or len(child_fields) != len(parent_fields):
            raise EntityGenerationError(
                f"{entity_name}: invalid mandatory relationship "
                f"mapping {child_fields} -> {parent_entity}.{parent_fields}."
            )

        identity_overlap = set(child_fields).intersection(identity_fields)

        if identity_overlap and not set(child_fields).issubset(identity_fields):
            raise EntityGenerationError(
                f"{entity_name}: mandatory relationship fields "
                f"{child_fields} must either all participate in the "
                "child identity or remain outside it."
            )

        matching_foreign_keys = [
            foreign_key
            for foreign_key in foreign_keys
            if tuple(foreign_key["child_fields"]) == child_fields
            and foreign_key["parent_entity"] == parent_entity
            and tuple(foreign_key["parent_fields"]) == parent_fields
        ]

        if len(matching_foreign_keys) != 1:
            raise EntityGenerationError(
                f"{entity_name}: mandatory relationship "
                f"{child_fields} -> {parent_entity}.{parent_fields} "
                "does not resolve to exactly one generation FK."
            )

        mapping_key = (
            child_fields,
            parent_entity,
            parent_fields,
        )

        if mapping_key in seen_mandatory_mappings:
            continue

        seen_mandatory_mappings.add(mapping_key)

        indexed_parent_keys = context.get_indexed_key_space(
            entity_name=parent_entity,
            fields=parent_fields,
        )

        if not indexed_parent_keys:
            raise EntityGenerationError(
                f"{entity_name}: mandatory parent participation "
                f"cannot be satisfied because {parent_entity} "
                "has no generated parent keys."
            )

        if len(indexed_parent_keys) > target_rows:
            raise EntityGenerationError(
                f"{entity_name}: mandatory parent participation "
                f"requires at least {len(indexed_parent_keys)} child "
                f"rows, but the configured population is {target_rows}."
            )

        mandatory_assignments.append(
            (child_fields, indexed_parent_keys)
        )

    # ONE_TO_ONE uniqueness is independent of mandatory parent coverage.
    # A child must receive a distinct parent key, but optional parent
    # participation allows unused parent keys.
    one_to_one_assignments: list[
        tuple[tuple[str, ...], list[tuple[Any, ...]]]
    ] = []

    seen_one_to_one_mappings: set[
        tuple[tuple[str, ...], str, tuple[str, ...]]
    ] = set()

    for relationship in one_to_one_relationships or []:
        child_fields = tuple(relationship["child_fields"])
        parent_entity = relationship["parent_entity"]
        parent_fields = tuple(relationship["parent_fields"])
        parent_participation = str(
            relationship.get("parent_participation", RELATIONSHIP_PARTICIPATION_OPTIONAL)
        ).strip().upper()

        if not child_fields or len(child_fields) != len(parent_fields):
            raise EntityGenerationError(
                f"{entity_name}: invalid ONE_TO_ONE relationship "
                f"mapping {child_fields} -> "
                f"{parent_entity}.{parent_fields}."
            )

        if parent_participation not in RELATIONSHIP_PARTICIPATION_VALUES:
            raise EntityGenerationError(
                f"{entity_name}: invalid parent participation "
                f"{parent_participation!r} for ONE_TO_ONE relationship."
            )

        identity_overlap = set(child_fields).intersection(identity_fields)

        if identity_overlap and not set(child_fields).issubset(identity_fields):
            raise EntityGenerationError(
                f"{entity_name}: ONE_TO_ONE relationship fields "
                f"{child_fields} must either all participate in the "
                "child identity or remain outside it."
            )

        matching_foreign_keys = [
            foreign_key
            for foreign_key in foreign_keys
            if tuple(foreign_key["child_fields"]) == child_fields
            and foreign_key["parent_entity"] == parent_entity
            and tuple(foreign_key["parent_fields"]) == parent_fields
        ]

        if len(matching_foreign_keys) != 1:
            raise EntityGenerationError(
                f"{entity_name}: ONE_TO_ONE relationship "
                f"{child_fields} -> {parent_entity}.{parent_fields} "
                "does not resolve to exactly one generation FK."
            )

        mapping_key = (
            child_fields,
            parent_entity,
            parent_fields,
        )

        if mapping_key in seen_one_to_one_mappings:
            continue

        seen_one_to_one_mappings.add(mapping_key)

        indexed_parent_keys = context.get_indexed_key_space(
            entity_name=parent_entity,
            fields=parent_fields,
        )

        if not indexed_parent_keys and target_rows > 0:
            raise EntityGenerationError(
                f"{entity_name}: ONE_TO_ONE relationship cannot be "
                f"satisfied because {parent_entity} has no generated "
                "parent keys."
            )

        if parent_participation == RELATIONSHIP_PARTICIPATION_MANDATORY:
            if len(indexed_parent_keys) != target_rows:
                raise EntityGenerationError(
                    f"{entity_name}: ONE_TO_ONE relationship with "
                    "mandatory parent participation requires exactly "
                    f"{len(indexed_parent_keys)} parent keys and "
                    f"{len(indexed_parent_keys)} child rows; "
                    f"the configured child population is {target_rows}."
                )
        elif len(indexed_parent_keys) < target_rows:
            raise EntityGenerationError(
                f"{entity_name}: ONE_TO_ONE relationship requires "
                f"at least {target_rows} distinct parent keys, but "
                f"{parent_entity} has only {len(indexed_parent_keys)}."
            )

        # Use a stable, distinct subset. Unused parent keys are valid
        # when parent participation is OPTIONAL.
        one_to_one_assignments.append(
            (child_fields, list(indexed_parent_keys[:target_rows]))
        )

    return mandatory_assignments, one_to_one_assignments
