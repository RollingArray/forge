"""foreign_key_validation.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates generated rows against an individual foreign key.

Responsibilities:
-----------------
- Collect complete parent keys.
- Check child references and composite-key completeness.
- Account for conversion errors.
- Produce per-foreign-key integrity metrics and diagnostics.
"""
from __future__ import annotations

from typing import Any, Callable

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RELATIONSHIP_PARTICIPATION_OPTIONAL,
)


def validate_foreign_key(
    *,
    foreign_key: dict[str, Any],
    field_types: dict[str, Any],
    conversion_errors: dict[tuple[str, int, str], dict[str, Any]],
    data_model_id: str,
    job_id: str,
    iter_typed_rows: Callable[..., Any],
    foreign_key_child_participation: dict[str, str],
    errors: list[str],
) -> dict[str, Any]:
    name = foreign_key["name"]
    source = foreign_key["source"]
    target = foreign_key["target"]

    child_entity = source["entity"]
    child_fields = tuple(source["fields"])

    parent_entity = target["entity"]
    parent_fields = tuple(target["fields"])

    parent_field_types = field_types.get(
        parent_entity,
        {},
    )

    def has_blank_component(value: Any) -> bool:
        return (
            value is None
            or (
                isinstance(value, str)
                and not value.strip()
            )
        )

    def key_is_complete(key: tuple[Any, ...]) -> bool:
        return not any(
            has_blank_component(value)
            for value in key
        )

    parent_conversion_error_rows = {
        row_number
        for error_entity, row_number, error_field in conversion_errors
        if (
            error_entity == parent_entity
            and error_field in parent_fields
        )
    }
    parent_conversion_error_count = sum(
        1
        for error_entity, _, error_field in conversion_errors
        if (
            error_entity == parent_entity
            and error_field in parent_fields
        )
    )

    parent_keys: set[tuple[Any, ...]] = set()
    for row_number, row in enumerate(
        iter_typed_rows(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=parent_entity,
            field_types=parent_field_types,
        ),
        start=1,
    ):
        if row_number in parent_conversion_error_rows:
            continue

        parent_key = tuple(row[field] for field in parent_fields)
        if key_is_complete(parent_key):
            parent_keys.add(parent_key)

    child_field_types = field_types.get(
        child_entity,
        {},
    )

    child_conversion_error_rows = {
        row_number
        for error_entity, row_number, error_field in conversion_errors
        if (
            error_entity == child_entity
            and error_field in child_fields
        )
    }
    child_conversion_error_count = sum(
        1
        for error_entity, _, error_field in conversion_errors
        if (
            error_entity == child_entity
            and error_field in child_fields
        )
    )

    source_rows_checked = 0
    invalid_reference_count = 0
    missing_field_count = 0
    null_reference_count = 0
    partial_null_reference_count = 0
    child_participation = foreign_key_child_participation.get(
        name,
        RELATIONSHIP_PARTICIPATION_MANDATORY,
    )

    for row_number, row in enumerate(
        iter_typed_rows(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=child_entity,
            field_types=child_field_types,
        ),
        start=1,
    ):
        source_rows_checked += 1

        if row_number in child_conversion_error_rows:
            continue

        try:
            child_key = tuple(
                row[field]
                for field in child_fields
            )
        except KeyError as exc:
            missing_field_count += 1
            errors.append(
                f"{child_entity}: FK "
                f"{name} field "
                f"{exc.args[0]!r} missing at row "
                f"{row_number}."
            )
            continue

        null_component_count = sum(
            1
            for value in child_key
            if has_blank_component(value)
        )

        if null_component_count == len(child_key):
            null_reference_count += 1

            if child_participation == RELATIONSHIP_PARTICIPATION_OPTIONAL:
                continue

            invalid_reference_count += 1
            errors.append(
                f"{child_entity}: FK {name} has a null or blank "
                f"reference despite MANDATORY child participation "
                f"at row {row_number}."
            )
            continue

        if null_component_count:
            partial_null_reference_count += 1
            invalid_reference_count += 1
            errors.append(
                f"{child_entity}: FK {name} has a partially null "
                f"composite key {child_key!r} at row {row_number}."
            )
            continue

        if (
            child_key not in parent_keys
            and not parent_conversion_error_count
        ):
            invalid_reference_count += 1
            errors.append(
                f"{child_entity}: FK "
                f"{name} references "
                f"missing {parent_entity} key "
                f"{child_key!r} at row {row_number}."
            )

    return {
        "source_entity": child_entity,
        "target_entity": parent_entity,
        "source_fields": list(child_fields),
        "target_fields": list(parent_fields),
        "source_rows_checked": source_rows_checked,
        "target_keys_available": len(parent_keys),
        "parent_conversion_error_count": (
            parent_conversion_error_count
        ),
        "child_conversion_error_count": (
            child_conversion_error_count
        ),
        "conversion_error_count": (
            parent_conversion_error_count
            + child_conversion_error_count
        ),
        "invalid_reference_count": invalid_reference_count,
        "missing_field_count": missing_field_count,
        "null_reference_count": null_reference_count,
        "partial_null_reference_count": (
            partial_null_reference_count
        ),
        "child_participation": child_participation,
    }
