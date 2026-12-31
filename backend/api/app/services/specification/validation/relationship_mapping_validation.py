"""
Relationship Mapping Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate relationship declarations against foreign-key mappings.

Responsibilities:
-----------------
- Normalize foreign-key candidates for relationship resolution.
- Resolve relationship cardinality and mapping direction.
- Verify resolved mappings against validated foreign keys.
- Generate deduplicated relationship mapping diagnostics.
"""

from typing import Any

from app.constants import diagnostic_vocabulary as diagnostic_codes
from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
)
from app.services.shared.relationships.endpoint import (
    normalize_foreign_key_mappings,
    resolve_relationship_mapping,
)


def build_relationship_resolution_candidates(
    specification: dict[str, Any],
) -> tuple:
    """Normalize parseable FK declarations for relationship resolution."""

    raw_foreign_keys = specification.get("foreign_keys", [])
    resolution_candidates = []

    if isinstance(raw_foreign_keys, list):
        for foreign_key in raw_foreign_keys:
            if not isinstance(foreign_key, dict):
                continue

            normalized_foreign_key = dict(foreign_key)

            for endpoint_name in ("source", "target"):
                endpoint = foreign_key.get(endpoint_name)
                if isinstance(endpoint, dict):
                    normalized_endpoint = dict(endpoint)
                    entity = normalized_endpoint.get("entity")
                    if isinstance(entity, str):
                        normalized_endpoint["entity"] = entity.strip()
                    normalized_foreign_key[endpoint_name] = normalized_endpoint

            try:
                candidates = normalize_foreign_key_mappings(
                    [normalized_foreign_key]
                )
            except (TypeError, ValueError):
                continue

            resolution_candidates.extend(candidates)

    return tuple(resolution_candidates)


def validate_relationship_mapping(
    relationship: dict[str, Any],
    source_endpoint: Any,
    target_endpoint: Any,
    source_entity: str,
    source_field: str | None,
    source_participation: str,
    target_participation: str,
    normalized_foreign_keys: tuple,
    valid_foreign_key_names: set[str],
    seen_resolution_errors: set[tuple],
    add,
    allow_unmapped_relationship_warnings: bool = False,
) -> None:
    """Resolve and report relationship-to-FK mapping diagnostics."""

    # Endpoint structure is validated by the caller. Invalid endpoints
    # must not reach the relationship mapping resolver.
    if source_endpoint is None or target_endpoint is None:
        return

    resolution = resolve_relationship_mapping(
        relationship,
        normalized_foreign_keys,
    )

    if resolution.is_mapped:
        if (
            resolution.foreign_key is not None
            and resolution.foreign_key.name in valid_foreign_key_names
        ):
            return

        # Invalid FK declarations already have their own findings.
        return

    diagnostic_code = resolution.diagnostic_code or (
        diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP_MAPPING
    )

    # MANY_TO_MANY is classified by capability diagnostics as an
    # unsupported relationship. Do not create a competing error.
    if diagnostic_code == diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_MANY_TO_MANY:
        return

    is_missing_foreign_key = (
        diagnostic_code
        == diagnostic_codes.DIAGNOSTIC_RELATIONSHIP_FK_NOT_FOUND
    )
    is_mandatory_to_mandatory = (
        source_participation == RELATIONSHIP_PARTICIPATION_MANDATORY
        and target_participation == RELATIONSHIP_PARTICIPATION_MANDATORY
    )

    if is_missing_foreign_key and not is_mandatory_to_mandatory:
        return

    finding_severity = (
        "warning"
        if (
            is_missing_foreign_key
            and allow_unmapped_relationship_warnings
        )
        else "error"
    )

    error_key = (
        source_endpoint.entity,
        source_endpoint.fields,
        target_endpoint.entity,
        target_endpoint.fields,
        relationship.get("type"),
        diagnostic_code,
    )
    if error_key in seen_resolution_errors:
        return
    seen_resolution_errors.add(error_key)

    add(
        finding_severity,
        "Relationship",
        diagnostic_code.replace("_", " ").title(),
        resolution.reason or (
            "The relationship could not be mapped to a valid "
            "foreign-key declaration."
        ),
        source_entity,
        source_field,
        (
            "Correct the relationship endpoints and cardinality, "
            "or define one complete ordered foreign-key mapping "
            "in the required direction."
        ),
    )
