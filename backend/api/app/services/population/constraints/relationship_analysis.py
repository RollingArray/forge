"""Relationship declaration analysis for population constraints.

Author:
-------
Ranjoy Sen

Purpose:
--------
Resolve and validate relationship declarations against canonical foreign-key mappings.

Responsibilities:
-----------------
- Build canonical foreign-key mapping representations.
- Resolve relationship declarations and endpoint direction.
- Validate relationship entities and referenced fields.
- Classify mapped, unmapped, invalid, and unsupported relationships.
- Record relationship diagnostics and analysis results.
"""

from __future__ import annotations

from typing import Any

from app.constants import diagnostic_vocabulary as diagnostic_codes
from app.models.relationship_resolution_status_model import RelationshipResolutionStatus
from app.services.shared.relationships.endpoint import (
    ForeignKeyMapping,
    resolve_relationship_mapping,
)

from .models import (
    ConstraintAnalysis,
    RelationshipAnalysis,
)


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


def analyze_relationships(
    specification: dict[str, Any],
    entity_map: dict[str, dict[str, Any]],
    fields_by_entity: dict[str, set[str]],
    fk_records: list[dict[str, Any]],
    result: ConstraintAnalysis,
) -> None:
    """Resolve and validate declared relationships."""
    # Resolve relationship declarations through the canonical resolver.
    canonical_foreign_keys = tuple(
        ForeignKeyMapping(
            name=fk["name"],
            child_entity=fk["child"],
            child_fields=fk["child_fields"],
            parent_entity=fk["parent"],
            parent_fields=fk["parent_fields"],
        )
        for fk in fk_records
    )

    relationships = specification.get("relationships", [])
    if not isinstance(relationships, list):
        _diagnostic(
            result, diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIPS, "ERROR",
            "Relationships must be a list.", "relationships",
        )
        relationships = []

    for index, relationship in enumerate(relationships, start=1):
        if not isinstance(relationship, dict):
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP, "ERROR",
                "Relationship must be an object.", f"relationship_{index}",
            )
            continue

        resolution = resolve_relationship_mapping(
            relationship,
            canonical_foreign_keys,
        )

        source_label = (
            resolution.source.reference
            if resolution.source is not None
            else str(relationship.get("source"))
        )
        target_label = (
            resolution.target.reference
            if resolution.target is not None
            else str(relationship.get("target"))
        )
        subject = f"{source_label}->{target_label}"

        rel_type = resolution.relationship_type
        source_participation = resolution.source_participation
        target_participation = resolution.target_participation

        def add_relationship(
            status: RelationshipResolutionStatus,
            reason: str,
            fk: ForeignKeyMapping | None = None,
            direction: str | None = None,
            child: str | None = None,
            parent: str | None = None,
        ) -> None:
            result.relationships.append(RelationshipAnalysis(
                source=source_label,
                target=target_label,
                relationship_type=rel_type,
                source_participation=source_participation,
                target_participation=target_participation,
                status=status,
                fk_name=fk.name if fk else None,
                fk_direction=direction,
                child_entity=child,
                parent_entity=parent,
                reason=reason,
            ))

        if resolution.status == RelationshipResolutionStatus.INVALID:
            reason = resolution.reason or "Invalid relationship declaration."
            add_relationship(RelationshipResolutionStatus.INVALID, reason)
            _diagnostic(
                result,
                resolution.diagnostic_code or diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP,
                "ERROR",
                reason,
                subject,
            )
            continue

        if resolution.status == RelationshipResolutionStatus.UNSUPPORTED:
            reason = resolution.reason or "Unsupported relationship declaration."
            add_relationship(RelationshipResolutionStatus.UNSUPPORTED, reason)

            if resolution.diagnostic_code == diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_MANY_TO_MANY:
                message = "Explicit junction or association evidence is required."
            else:
                message = reason

            _diagnostic(
                result,
                resolution.diagnostic_code or diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_RELATIONSHIP_TYPE,
                "WARNING",
                message,
                subject,
            )
            continue

        source_endpoint = resolution.source
        target_endpoint = resolution.target

        if source_endpoint is None or target_endpoint is None:
            reason = "Relationship endpoints could not be resolved."
            add_relationship(RelationshipResolutionStatus.INVALID, reason)
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP_ENDPOINT, "ERROR",
                reason, subject,
            )
            continue

        source_entity = source_endpoint.entity
        target_entity = target_endpoint.entity
        source_fields = source_endpoint.fields
        target_fields = target_endpoint.fields

        if source_entity not in entity_map or target_entity not in entity_map:
            reason = "Relationship references an unknown entity."
            add_relationship(RelationshipResolutionStatus.INVALID, reason)
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_UNKNOWN_RELATIONSHIP_ENTITY, "ERROR",
                reason, subject,
            )
            continue

        missing_source_fields = (
            set(source_fields) - fields_by_entity[source_entity]
        )
        missing_target_fields = (
            set(target_fields) - fields_by_entity[target_entity]
        )

        if missing_source_fields or missing_target_fields:
            missing = []
            if missing_source_fields:
                missing.append(
                    f"{source_entity}: {sorted(missing_source_fields)}"
                )
            if missing_target_fields:
                missing.append(
                    f"{target_entity}: {sorted(missing_target_fields)}"
                )

            reason = (
                "Relationship references unknown fields: "
                + "; ".join(missing)
            )
            add_relationship(RelationshipResolutionStatus.INVALID, reason)
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_UNKNOWN_RELATIONSHIP_FIELD, "ERROR",
                reason, subject,
            )
            continue

        if resolution.status != RelationshipResolutionStatus.MAPPED:
            reason = resolution.reason or "Relationship FK mapping is unresolved."
            add_relationship(RelationshipResolutionStatus.UNMAPPED, reason)
            _diagnostic(
                result,
                resolution.diagnostic_code or diagnostic_codes.DIAGNOSTIC_RELATIONSHIP_FK_NOT_FOUND,
                "WARNING",
                reason,
                subject,
            )
            continue

        foreign_key = resolution.foreign_key
        if foreign_key is None:
            reason = "Mapped relationship has no resolved foreign key."
            add_relationship(RelationshipResolutionStatus.INVALID, reason)
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP_MAPPING, "ERROR",
                reason, subject,
            )
            continue

        add_relationship(
            RelationshipResolutionStatus.MAPPED,
            "Complete ordered FK mapping matches the generation validator. "
            "Row-level cardinality and participation still require "
            "generation-time verification.",
            foreign_key,
            resolution.direction,
            resolution.child_entity,
            resolution.parent_entity,
        )

