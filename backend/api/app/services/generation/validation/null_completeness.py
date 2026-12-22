"""
File: null_completeness.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Measures null and blank-field completeness in generated artifacts.

Responsibilities:
-----------------
- Inspect generated rows for each declared entity field.
- Count null and blank values.
- Calculate per-field missing rates.
- Aggregate null-completeness evidence.
"""
from __future__ import annotations

from typing import Any, Callable


def validate_null_completeness(
    *,
    entities: list[dict[str, Any]],
    field_types: dict[str, Any],
    data_model_id: str,
    job_id: str,
    iter_typed_rows: Callable[..., Any],
) -> dict[str, Any]:
    """Calculate null and blank-field completeness evidence."""
    null_fields: dict[str, Any] = {}

    for entity in entities:
        entity_name = entity["name"]

        for field in entity.get("fields", []):
            field_name = field["name"]

            rows_checked = 0
            missing_count = 0

            for row in iter_typed_rows(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
                field_types=field_types.get(
                    entity_name,
                    {},
                ),
            ):
                rows_checked += 1

                value = row.get(field_name)

                if value is None or value == "":
                    missing_count += 1

            missing_rate = (
                missing_count / rows_checked
                if rows_checked
                else 0.0
            )

            null_fields[
                f"{entity_name}.{field_name}"
            ] = {
                "entity": entity_name,
                "field": field_name,
                "rows_checked": rows_checked,
                "missing_count": missing_count,
                "missing_rate": missing_rate,
            }

    return {
        "fields_checked": len(null_fields),
        "fields": null_fields,
        "rows_checked": sum(
            metric["rows_checked"]
            for metric in null_fields.values()
        ),
        "missing_count": sum(
            metric["missing_count"]
            for metric in null_fields.values()
        ),
    }
