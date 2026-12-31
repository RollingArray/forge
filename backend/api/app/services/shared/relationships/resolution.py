"""File: resolution.py

Relationship Mapping Resolution

Author:
-------
Ranjoy Sen

Purpose:
--------
Resolve relationship declarations against foreign-key mappings.

Responsibilities:
-----------------
- Validate relationship endpoint declarations.
- Evaluate relationship cardinality and direction.
- Match complete ordered foreign-key mappings.
- Return structured resolution diagnostics.
"""

from typing import Any

from app.constants import diagnostic_vocabulary as diagnostic_codes
from app.constants.specification_vocabulary import (
    MAPPED_RELATIONSHIP_TYPES,
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RELATIONSHIP_PARTICIPATION_VALUES,
    RELATIONSHIP_TYPE_MANY_TO_MANY,
    RELATIONSHIP_TYPE_MANY_TO_ONE,
    RELATIONSHIP_TYPE_ONE_TO_MANY,
    RELATIONSHIP_TYPE_ONE_TO_ONE,
)
from app.models.relationship_resolution_status_model import RelationshipResolutionStatus
from app.services.shared.relationships.models import (
    ForeignKeyMapping,
    RelationshipEndpoint,
    RelationshipResolution,
)
from app.services.shared.relationships.parsing import parse_relationship_endpoint


def resolve_relationship_mapping(
    relationship: Any,
    foreign_keys: tuple[ForeignKeyMapping, ...],
) -> RelationshipResolution:
    """Resolve one relationship using exact ordered FK endpoint mappings.

    Direction is defined relative to the relationship declaration:
      FORWARD: FK child is relationship source.
      REVERSE: FK child is relationship target.

    ONE_TO_MANY requires REVERSE direction.
    MANY_TO_ONE requires FORWARD direction.
    ONE_TO_ONE accepts either direction.
    Direct MANY_TO_MANY remains unsupported until an explicit association
    mapping contract is introduced.
    """

    if not isinstance(relationship, dict):
        return RelationshipResolution(
            status=RelationshipResolutionStatus.INVALID,
            source=None,
            target=None,
            relationship_type="UNKNOWN",
            source_participation=RELATIONSHIP_PARTICIPATION_MANDATORY,
            target_participation=RELATIONSHIP_PARTICIPATION_MANDATORY,
            reason="Relationship must be an object.",
            diagnostic_code=diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP,
        )

    relationship_type = str(
        relationship.get("type", "UNKNOWN")
    ).strip().upper()

    source_participation = str(
        relationship.get("source_participation", RELATIONSHIP_PARTICIPATION_MANDATORY)
    ).strip().upper()
    target_participation = str(
        relationship.get("target_participation", RELATIONSHIP_PARTICIPATION_MANDATORY)
    ).strip().upper()

    source: RelationshipEndpoint | None = None
    target: RelationshipEndpoint | None = None

    try:
        source = parse_relationship_endpoint(
            relationship.get("source"), "source"
        )
        target = parse_relationship_endpoint(
            relationship.get("target"), "target"
        )
    except ValueError as exc:
        return RelationshipResolution(
            status=RelationshipResolutionStatus.INVALID,
            source=source,
            target=target,
            relationship_type=relationship_type,
            source_participation=source_participation,
            target_participation=target_participation,
            reason=str(exc),
            diagnostic_code=diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP_ENDPOINT,
        )

    if (
        source_participation not in RELATIONSHIP_PARTICIPATION_VALUES
        or target_participation not in RELATIONSHIP_PARTICIPATION_VALUES
    ):
        return RelationshipResolution(
            status=RelationshipResolutionStatus.INVALID,
            source=source,
            target=target,
            relationship_type=relationship_type,
            source_participation=source_participation,
            target_participation=target_participation,
            reason="Participation must be MANDATORY or OPTIONAL.",
            diagnostic_code=diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP_PARTICIPATION,
        )

    if relationship_type == RELATIONSHIP_TYPE_MANY_TO_MANY:
        return RelationshipResolution(
            status=RelationshipResolutionStatus.UNSUPPORTED,
            source=source,
            target=target,
            relationship_type=relationship_type,
            source_participation=source_participation,
            target_participation=target_participation,
            reason=(
                "Direct MANY_TO_MANY declarations do not identify an "
                "association mapping."
            ),
            diagnostic_code=diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_MANY_TO_MANY,
        )

    if relationship_type not in MAPPED_RELATIONSHIP_TYPES:
        return RelationshipResolution(
            status=RelationshipResolutionStatus.UNSUPPORTED,
            source=source,
            target=target,
            relationship_type=relationship_type,
            source_participation=source_participation,
            target_participation=target_participation,
            reason=f"Unsupported relationship type: {relationship_type}.",
            diagnostic_code=diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_RELATIONSHIP_TYPE,
        )

    matching: list[tuple[ForeignKeyMapping, str]] = []
    partial_composite = False

    for foreign_key in foreign_keys:
        forward = (
            foreign_key.child_entity == source.entity
            and foreign_key.child_fields == source.fields
            and foreign_key.parent_entity == target.entity
            and foreign_key.parent_fields == target.fields
        )
        reverse = (
            foreign_key.child_entity == target.entity
            and foreign_key.child_fields == target.fields
            and foreign_key.parent_entity == source.entity
            and foreign_key.parent_fields == source.fields
        )

        if forward:
            matching.append((foreign_key, "FORWARD"))
        elif reverse:
            matching.append((foreign_key, "REVERSE"))
        elif (
            foreign_key.child_entity == source.entity
            and foreign_key.parent_entity == target.entity
            and bool(set(source.fields) & set(foreign_key.child_fields))
            and bool(set(target.fields) & set(foreign_key.parent_fields))
        ) or (
            foreign_key.child_entity == target.entity
            and foreign_key.parent_entity == source.entity
            and bool(set(target.fields) & set(foreign_key.child_fields))
            and bool(set(source.fields) & set(foreign_key.parent_fields))
        ):
            partial_composite = True

    expected_direction = {
        RELATIONSHIP_TYPE_ONE_TO_ONE: None,
        RELATIONSHIP_TYPE_ONE_TO_MANY: "REVERSE",
        RELATIONSHIP_TYPE_MANY_TO_ONE: "FORWARD",
    }[relationship_type]

    compatible = [
        (foreign_key, direction)
        for foreign_key, direction in matching
        if expected_direction is None or direction == expected_direction
    ]

    if len(compatible) != 1:
        if len(compatible) > 1:
            reason = "Multiple compatible foreign keys match this relationship."
            code = diagnostic_codes.DIAGNOSTIC_AMBIGUOUS_RELATIONSHIP_MAPPING
        elif partial_composite:
            reason = (
                "Relationship endpoints match only part of a composite "
                "foreign key."
            )
            code = diagnostic_codes.DIAGNOSTIC_PARTIAL_COMPOSITE_RELATIONSHIP_MAPPING
        elif matching:
            reason = (
                "Matching foreign keys exist, but their direction conflicts "
                "with the declared cardinality."
            )
            code = diagnostic_codes.DIAGNOSTIC_RELATIONSHIP_DIRECTION_MISMATCH
        else:
            reason = (
                "A complete ordered foreign key mapping in the expected "
                "direction could not be established."
            )
            code = diagnostic_codes.DIAGNOSTIC_RELATIONSHIP_FK_NOT_FOUND

        return RelationshipResolution(
            status=RelationshipResolutionStatus.UNMAPPED,
            source=source,
            target=target,
            relationship_type=relationship_type,
            source_participation=source_participation,
            target_participation=target_participation,
            reason=reason,
            diagnostic_code=code,
        )

    foreign_key, direction = compatible[0]
    child_entity = (
        source.entity if direction == "FORWARD" else target.entity
    )
    parent_entity = (
        target.entity if direction == "FORWARD" else source.entity
    )

    return RelationshipResolution(
        status=RelationshipResolutionStatus.MAPPED,
        source=source,
        target=target,
        relationship_type=relationship_type,
        source_participation=source_participation,
        target_participation=target_participation,
        foreign_key=foreign_key,
        direction=direction,
        child_entity=child_entity,
        parent_entity=parent_entity,
        reason=(
            "Complete ordered FK mapping matches the declared relationship. "
            "Row-level cardinality and participation require generation-time "
            "verification."
        ),
    )
