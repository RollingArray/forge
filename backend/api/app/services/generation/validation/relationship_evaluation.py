"""
File: relationship_evaluation.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Evaluates one relationship's canonical mapping and cardinality.

Responsibilities:
-----------------
- Resolve canonical relationship endpoint mappings.
- Validate endpoint entities and fields.
- Prepare generated relationship rows.
- Evaluate relationship cardinality.
"""
from __future__ import annotations

from typing import Any, Callable

from app.models.generation_validation_status_model import GenerationValidationStatus
from app.models.relationship_resolution_status_model import RelationshipResolutionStatus
from app.services.generation.validation.relationship_cardinality import (
    evaluate_relationship_cardinality,
)
from app.services.generation.validation.relationship_rows import (
    prepare_relationship_rows,
)
from app.services.shared.relationships.endpoint import resolve_relationship_mapping


def evaluate_relationship(
    *,
    index: int,
    relationship: Any,
    canonical_foreign_keys: list[Any],
    canonical_foreign_key_error: str | None,
    entity_map: dict[str, Any],
    field_types: dict[str, Any],
    data_model_id: str,
    job_id: str,
    conversion_errors: dict[tuple[str, int, str], dict[str, Any]],
    iter_typed_rows: Callable[..., Any],
) -> dict[str, Any]:
    relationship_data = (
        relationship if isinstance(relationship, dict) else {}
    )

    source_ref = relationship_data.get(
        "source", f"relationship_{index}"
    )
    target_ref = relationship_data.get(
        "target", "unknown_target"
    )

    resolution = resolve_relationship_mapping(
        relationship,
        canonical_foreign_keys,
    )

    relationship_type = resolution.relationship_type
    source_participation = resolution.source_participation
    target_participation = resolution.target_participation

    details: dict[str, Any] = {
        "source": source_ref,
        "target": target_ref,
        "type": relationship_type,
        "source_participation": source_participation,
        "target_participation": target_participation,
        "resolution_status": resolution.status,
        "diagnostic_code": resolution.diagnostic_code,
    }
    status = GenerationValidationStatus.NOT_EVALUATED

    if canonical_foreign_key_error is not None:
        status = GenerationValidationStatus.FAILED
        details["reason"] = (
            "Foreign-key declarations could not be normalized: "
            f"{canonical_foreign_key_error}"
        )

    elif resolution.status == RelationshipResolutionStatus.INVALID:
        status = GenerationValidationStatus.FAILED
        details["reason"] = resolution.reason

    elif resolution.status == RelationshipResolutionStatus.UNSUPPORTED:
        details["reason"] = resolution.reason

    elif resolution.status == RelationshipResolutionStatus.UNMAPPED:
        details["reason"] = resolution.reason

    elif resolution.status == RelationshipResolutionStatus.MAPPED:
        source = resolution.source
        target = resolution.target
        foreign_key = resolution.foreign_key

        # A MAPPED result must contain all canonical endpoint data.
        if (
            source is None
            or target is None
            or foreign_key is None
            or resolution.child_entity is None
            or resolution.parent_entity is None
            or resolution.direction is None
        ):
            status = GenerationValidationStatus.FAILED
            details["reason"] = (
                "Canonical relationship resolution returned an "
                "incomplete mapping."
            )
        else:
            source_entity = source.entity
            source_fields = source.fields
            target_entity = target.entity
            target_fields = target.fields

            details.update({
                "source_entity": source_entity,
                "source_fields": list(source_fields),
                "target_entity": target_entity,
                "target_fields": list(target_fields),
                "foreign_key_name": foreign_key.name,
                "foreign_key_direction": resolution.direction,
                "matching_foreign_keys": [{
                    "name": foreign_key.name,
                    "direction": resolution.direction,
                }],
                "compatible_foreign_keys": [{
                    "name": foreign_key.name,
                    "direction": resolution.direction,
                }],
            })

            # Preserve the singular evidence fields used by existing
            # consumers when the endpoint consists of one field.
            if len(source_fields) == 1:
                details["source_field"] = source_fields[0]
            if len(target_fields) == 1:
                details["target_field"] = target_fields[0]

            child_entity = resolution.child_entity
            parent_entity = resolution.parent_entity
            child_fields = foreign_key.child_fields
            parent_fields = foreign_key.parent_fields

            details.update({
                "child_entity": child_entity,
                "child_fields": list(child_fields),
                "parent_entity": parent_entity,
                "parent_fields": list(parent_fields),
            })

            if len(child_fields) == 1:
                details["child_field"] = child_fields[0]
            if len(parent_fields) == 1:
                details["parent_field"] = parent_fields[0]

            missing_entities = [
                entity_name
                for entity_name in (source_entity, target_entity)
                if entity_name not in entity_map
            ]
            missing_source_fields = [
                field_name
                for field_name in source_fields
                if field_name not in field_types.get(
                    source_entity, {}
                )
            ]
            missing_target_fields = [
                field_name
                for field_name in target_fields
                if field_name not in field_types.get(
                    target_entity, {}
                )
            ]

            if (
                missing_entities
                or missing_source_fields
                or missing_target_fields
            ):
                status = GenerationValidationStatus.FAILED
                details["reason"] = (
                    "A declared relationship endpoint entity or "
                    "field does not exist in the specification."
                )
                details["missing_entities"] = missing_entities
                details["missing_source_fields"] = (
                    missing_source_fields
                )
                details["missing_target_fields"] = (
                    missing_target_fields
                )
            else:
                (
                    child_rows,
                    parent_rows,
                    valid_child_rows,
                    valid_parent_rows,
                    child_missing,
                    parent_missing,
                    child_conversion_error_count,
                    parent_conversion_error_count,
                ) = prepare_relationship_rows(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    child_entity=child_entity,
                    parent_entity=parent_entity,
                    child_fields=child_fields,
                    parent_fields=parent_fields,
                    source_entity=source_entity,
                    target_entity=target_entity,
                    source_fields=source_fields,
                    target_fields=target_fields,
                    field_types=field_types,
                    conversion_errors=conversion_errors,
                    iter_typed_rows=iter_typed_rows,
                    details=details,
                )

                status, details = evaluate_relationship_cardinality(
                    status=status,
                    details=details,
                    child_rows=child_rows,
                    parent_rows=parent_rows,
                    valid_child_rows=valid_child_rows,
                    valid_parent_rows=valid_parent_rows,
                    child_missing=child_missing,
                    parent_missing=parent_missing,
                    child_conversion_error_count=(
                        child_conversion_error_count
                    ),
                    parent_conversion_error_count=(
                        parent_conversion_error_count
                    ),
                    child_fields=child_fields,
                    parent_fields=parent_fields,
                    resolution=resolution,
                    relationship_type=relationship_type,
                    source_participation=source_participation,
                    target_participation=target_participation,
                )


    return {
        "rule_id": f"relationship:{index}:{source_ref}->{target_ref}",
        "category": "RELATIONSHIP_CARDINALITY",
        "status": status,
        "evaluated": status != GenerationValidationStatus.NOT_EVALUATED,
        "details": details or {},
    }
