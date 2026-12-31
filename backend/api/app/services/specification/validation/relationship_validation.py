"""
Relationship Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate canonical structured relationship declarations.

Responsibilities:
-----------------
- Parse and validate source and target endpoints.
- Verify referenced entities and fields.
- Validate relationship types and participation rules.
- Detect duplicate relationship declarations.
"""

from typing import Any

from app.constants import diagnostic_vocabulary as diagnostic_codes
from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RELATIONSHIP_PARTICIPATION_VALUES,
    RELATIONSHIP_TYPES,
)
from app.services.shared.relationships.endpoint import (
    parse_relationship_endpoint,
)
from app.services.specification.validation.relationship_mapping_validation import (
    build_relationship_resolution_candidates,
    validate_relationship_mapping,
)


def validate_relationships(
    specification: dict[str, Any],
    entity_names: set[str],
    fields_by_entity: dict[str, set[str]],
    valid_foreign_key_names: set[str],
    add,
    allow_unmapped_relationship_warnings: bool = False,
) -> None:
    """Validate canonical structured relationship endpoints."""

    relationships = specification.get("relationships", [])

    valid_types = RELATIONSHIP_TYPES
    valid_participation = RELATIONSHIP_PARTICIPATION_VALUES

    seen_relationships: set[tuple] = set()

    normalized_foreign_keys = build_relationship_resolution_candidates(specification)

    seen_resolution_errors: set[tuple] = set()

    for index, relationship in enumerate(relationships, start=1):
                if not isinstance(relationship, dict):
                    add(
                        "error",
                        "Relationship",
                        "Invalid relationship definition",
                        f"Relationship entry {index} must be an object.",
                    )
                    continue

                endpoints: dict[str, Any] = {}
                endpoint_valid: dict[str, bool] = {}

                for role in ("source", "target"):
                    raw = relationship.get(role)
                    parsed = None
                    valid = True

                    try:
                        parsed = parse_relationship_endpoint(raw, role)
                    except ValueError as exc:
                        add(
                            "error",
                            "Relationship",
                            f"Invalid {role} endpoint",
                            str(exc),
                            None,
                        )
                        valid = False

                    if parsed is not None:
                        entity = parsed.entity
                        fields = parsed.fields

                        if entity not in entity_names:
                            add(
                                "error",
                                "Relationship",
                                f"Unknown {role} entity",
                                (
                                    f"{role.capitalize()} entity '{entity}' "
                                    "is not defined in the specification."
                                ),
                                entity,
                            )
                            valid = False
                        else:
                            for field in fields:
                                if field not in fields_by_entity.get(entity, set()):
                                    add(
                                        "error",
                                        "Relationship",
                                        f"Unknown {role} field",
                                        (
                                            f"{role.capitalize()} field "
                                            f"'{entity}.{field}' is not defined "
                                            "in the specification."
                                        ),
                                        entity,
                                        field,
                                    )
                                    valid = False

                        endpoints[role] = parsed

                    endpoint_valid[role] = valid

                source_endpoint = endpoints.get("source")
                target_endpoint = endpoints.get("target")
                source_entity = (
                    source_endpoint.entity if source_endpoint else None
                )
                target_entity = (
                    target_endpoint.entity if target_endpoint else None
                )
                source_field = (
                    source_endpoint.fields[0]
                    if source_endpoint and source_endpoint.fields
                    else None
                )

                relationship_type = relationship.get("type")
                if not isinstance(relationship_type, str) or relationship_type not in valid_types:
                    add(
                        "error",
                        "Relationship",
                        "Invalid relationship type",
                        (
                            f"Relationship uses invalid type "
                            f"'{relationship_type}'. Expected one of: "
                            f"{', '.join(sorted(valid_types))}."
                        ),
                        source_entity,
                        source_field,
                    )

                source_participation = relationship.get(
                    "source_participation",
                    RELATIONSHIP_PARTICIPATION_MANDATORY,
                )
                target_participation = relationship.get(
                    "target_participation",
                    RELATIONSHIP_PARTICIPATION_MANDATORY,
                )

                if (
                    source_endpoint is not None
                    and target_endpoint is not None
                    and isinstance(relationship_type, str)
                    and isinstance(source_participation, str)
                    and isinstance(target_participation, str)
                ):
                    relationship_key = (
                        source_endpoint.entity,
                        source_endpoint.fields,
                        target_endpoint.entity,
                        target_endpoint.fields,
                        relationship_type.strip().upper(),
                        source_participation.strip().upper(),
                        target_participation.strip().upper(),
                    )
                    if relationship_key in seen_relationships:
                        add(
                            "error",
                            "Relationship",
                            "Duplicate relationship definition",
                            (
                                f"Relationship {source_endpoint.reference} → "
                                f"{target_endpoint.reference} is declared more than once."
                            ),
                            source_entity,
                            source_field,
                        )
                    else:
                        seen_relationships.add(relationship_key)

                if not isinstance(source_participation, str) or source_participation not in valid_participation:
                    add(
                        "error",
                        "Relationship",
                        "Invalid source participation",
                        (
                            f"Relationship uses invalid source participation "
                            f"'{source_participation}'. Expected MANDATORY "
                            "or OPTIONAL."
                        ),
                        source_entity,
                        source_field,
                    )

                if not isinstance(target_participation, str) or target_participation not in valid_participation:
                    add(
                        "error",
                        "Relationship",
                        "Invalid target participation",
                        (
                            f"Relationship uses invalid target participation "
                            f"'{target_participation}'. Expected MANDATORY "
                            "or OPTIONAL."
                        ),
                        source_entity,
                        source_field,
                    )

                validate_relationship_mapping(
                    relationship,
                    source_endpoint,
                    target_endpoint,
                    source_entity,
                    source_field,
                    source_participation,
                    target_participation,
                    normalized_foreign_keys,
                    valid_foreign_key_names,
                    seen_resolution_errors,
                    add,
                    allow_unmapped_relationship_warnings=(
                        allow_unmapped_relationship_warnings
                    ),
                )
