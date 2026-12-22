"""
File: relationship_rows.py
Relationship Row Preparation

Author:
-------
Ranjoy Sen

Purpose:
--------
Prepares typed relationship endpoint rows and calculates row-level completeness and conversion metrics.

Responsibilities:
-----------------
- Load typed child and parent endpoint rows.
- Track endpoint conversion failures.
- Exclude rows with failed endpoint conversions.
- Calculate missing-field and row preparation metrics.
"""
from __future__ import annotations

from typing import Any, Callable


def prepare_relationship_rows(
    *,
    data_model_id: str,
    job_id: str,
    child_entity: str,
    parent_entity: str,
    child_fields: tuple[str, ...],
    parent_fields: tuple[str, ...],
    source_entity: str,
    target_entity: str,
    source_fields: tuple[str, ...],
    target_fields: tuple[str, ...],
    field_types: dict[str, Any],
    conversion_errors: dict[tuple[str, int, str], dict[str, Any]],
    iter_typed_rows: Callable[..., Any],
    details: dict[str, Any],
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    int,
    int,
    int,
    int,
]:
    child_rows = list(iter_typed_rows(
        data_model_id=data_model_id,
        job_id=job_id,
        entity_name=child_entity,
        field_types=field_types[child_entity],
    ))
    parent_rows = list(iter_typed_rows(
        data_model_id=data_model_id,
        job_id=job_id,
        entity_name=parent_entity,
        field_types=field_types[parent_entity],
    ))

    child_conversion_error_rows = {
        row_number
        for error_entity, row_number, error_field
        in conversion_errors
        if (
            error_entity == child_entity
            and error_field in child_fields
        )
    }
    parent_conversion_error_rows = {
        row_number
        for error_entity, row_number, error_field
        in conversion_errors
        if (
            error_entity == parent_entity
            and error_field in parent_fields
        )
    }
    child_conversion_error_count = sum(
        1
        for error_entity, _, error_field
        in conversion_errors
        if (
            error_entity == child_entity
            and error_field in child_fields
        )
    )
    parent_conversion_error_count = sum(
        1
        for error_entity, _, error_field
        in conversion_errors
        if (
            error_entity == parent_entity
            and error_field in parent_fields
        )
    )

    valid_child_rows = [
        row
        for row_number, row in enumerate(
            child_rows, start=1
        )
        if row_number not in child_conversion_error_rows
    ]
    valid_parent_rows = [
        row
        for row_number, row in enumerate(
            parent_rows, start=1
        )
        if row_number not in parent_conversion_error_rows
    ]

    details.update({
        "child_conversion_error_count": (
            child_conversion_error_count
        ),
        "parent_conversion_error_count": (
            parent_conversion_error_count
        ),
        "conversion_error_count": (
            child_conversion_error_count
            + parent_conversion_error_count
        ),
    })


    def row_has_missing_fields(
        row: dict[str, Any],
        fields: tuple[str, ...],
    ) -> bool:
        return any(
            field_name not in row
            for field_name in fields
        )



    child_missing = sum(
        1 for row in child_rows
        if row_has_missing_fields(row, child_fields)
    )
    parent_missing = sum(
        1 for row in parent_rows
        if row_has_missing_fields(row, parent_fields)
    )

    source_rows = (
        child_rows
        if source_entity == child_entity
        else parent_rows
    )
    target_rows = (
        child_rows
        if target_entity == child_entity
        else parent_rows
    )

    details.update({
        "child_rows_checked": len(child_rows),
        "parent_rows_checked": len(parent_rows),
        "source_missing_field_count": sum(
            1 for row in source_rows
            if row_has_missing_fields(
                row, source_fields
            )
        ),
        "target_missing_field_count": sum(
            1 for row in target_rows
            if row_has_missing_fields(
                row, target_fields
            )
        ),
    })

    return (
        child_rows,
        parent_rows,
        valid_child_rows,
        valid_parent_rows,
        child_missing,
        parent_missing,
        child_conversion_error_count,
        parent_conversion_error_count,
    )
