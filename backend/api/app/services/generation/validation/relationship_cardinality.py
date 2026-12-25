"""
File: relationship_cardinality.py
Relationship Cardinality Evaluation

Author:
-------
Ranjoy Sen

Purpose:
--------
Evaluates generated relationship endpoint rows for uniqueness, reference validity, cardinality, and participation.

Responsibilities:
-----------------
- Evaluate empty and incomplete endpoint datasets.
- Detect duplicate parent endpoint values.
- Detect dangling and duplicate child references.
- Evaluate mandatory participation and relationship cardinality.
- Return the original relationship status and evidence details.
"""
from __future__ import annotations

from typing import Any

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RELATIONSHIP_TYPE_ONE_TO_ONE,
)
from app.models.generation_validation_status_model import GenerationValidationStatus


def _row_key(
    row: dict[str, Any],
    fields: tuple[str, ...],
) -> tuple[Any, ...]:
    return tuple(row.get(field_name) for field_name in fields)


def _has_blank_component(value: Any) -> bool:
    return (
        value is None
        or (
            isinstance(value, str)
            and not value.strip()
        )
    )


def _key_is_complete(key: tuple[Any, ...]) -> bool:
    return not any(
        _has_blank_component(value)
        for value in key
    )


def evaluate_relationship_cardinality(
    *,
    status: GenerationValidationStatus,
    details: dict[str, Any],
    child_rows: list[dict[str, Any]],
    parent_rows: list[dict[str, Any]],
    valid_child_rows: list[dict[str, Any]],
    valid_parent_rows: list[dict[str, Any]],
    child_missing: int,
    parent_missing: int,
    child_conversion_error_count: int,
    parent_conversion_error_count: int,
    child_fields: tuple[str, ...],
    parent_fields: tuple[str, ...],
    resolution: Any,
    relationship_type: str,
    source_participation: str | None,
    target_participation: str | None,
) -> tuple[GenerationValidationStatus, dict[str, Any]]:
    if not child_rows or not parent_rows:
        details["reason"] = (
            "At least one endpoint has no generated "
            "rows; relationship conformance cannot "
            "be established."
        )

    elif child_missing or parent_missing:
        status = GenerationValidationStatus.FAILED
        details["reason"] = (
            "One or more generated rows are missing a "
            "declared relationship endpoint field."
        )

    else:
        parent_values = [
            _row_key(row, parent_fields)
            for row in valid_parent_rows
        ]
        parent_non_null = [
            key for key in parent_values
            if _key_is_complete(key)
        ]

        parent_value_counts: dict[
            tuple[Any, ...], int
        ] = {}
        for key in parent_non_null:
            parent_value_counts[key] = (
                parent_value_counts.get(key, 0) + 1
            )

        child_values = [
            _row_key(row, child_fields)
            for row in valid_child_rows
        ]
        child_null_count = sum(
            1 for key in child_values
            if not _key_is_complete(key)
        )
        child_non_null = [
            key for key in child_values
            if _key_is_complete(key)
        ]

        parent_value_set = set(parent_non_null)
        dangling_values = (
            set(child_non_null) - parent_value_set
            if not parent_conversion_error_count
            else set()
        )

        child_reference_counts: dict[
            tuple[Any, ...], int
        ] = {}
        for key in child_non_null:
            child_reference_counts[key] = (
                child_reference_counts.get(key, 0) + 1
            )

        duplicate_parent_values = sum(
            count - 1
            for count in parent_value_counts.values()
            if count > 1
        )
        duplicate_child_references = sum(
            count - 1
            for count in child_reference_counts.values()
            if count > 1
        )
        parents_without_children = (
            sum(
                1 for key in parent_value_set
                if child_reference_counts.get(key, 0) == 0
            )
            if not child_conversion_error_count
            else None
        )

        details.update({
            "parent_distinct_values": len(
                parent_value_set
            ),
            "parent_duplicate_rows": (
                duplicate_parent_values
            ),
            "child_non_null_reference_count": (
                len(child_non_null)
            ),
            "child_null_count": child_null_count,
            "dangling_reference_count": (
                len(dangling_values)
            ),
            "duplicate_child_reference_rows": (
                duplicate_child_references
            ),
            "parents_without_children": (
                parents_without_children
            ),
        })

        reasons: list[str] = []

        if duplicate_parent_values:
            reasons.append(
                "The referenced parent endpoint is "
                "not unique."
            )

        if dangling_values:
            reasons.append(
                "One or more child references do not "
                "match a parent endpoint value."
            )

        child_participation = (
            source_participation
            if resolution.direction == "FORWARD"
            else target_participation
        )
        parent_participation = (
            target_participation
            if resolution.direction == "FORWARD"
            else source_participation
        )

        if (
            child_participation == RELATIONSHIP_PARTICIPATION_MANDATORY
            and child_null_count
        ):
            reasons.append(
                "Mandatory child-side participation "
                "has null or blank references."
            )

        if (
            parent_participation == RELATIONSHIP_PARTICIPATION_MANDATORY
            and parents_without_children
        ):
            reasons.append(
                "Mandatory parent-side participation "
                "has parent records with no related child."
            )

        if (
            relationship_type == RELATIONSHIP_TYPE_ONE_TO_ONE
            and duplicate_child_references
        ):
            reasons.append(
                "ONE_TO_ONE cardinality is violated "
                "because multiple child records "
                "reference the same parent."
            )

        if reasons:
            status = GenerationValidationStatus.FAILED
            details["reasons"] = reasons
            details["reason"] = (
                "Row-level relationship checks found "
                "one or more conformance violations."
            )
        elif (
            child_conversion_error_count
            or parent_conversion_error_count
        ):
            status = GenerationValidationStatus.NOT_EVALUATED
            details["reason"] = (
                "One or more relationship endpoint values "
                "could not be converted to their declared "
                "types; conformance cannot be established."
            )
        else:
            status = GenerationValidationStatus.PASSED
            details["reason"] = (
                "Canonical FK mapping, parent endpoint "
                "uniqueness, reference validity, "
                "cardinality, and declared participation "
                "checks passed."
            )

    return status, details
