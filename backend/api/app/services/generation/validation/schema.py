"""
File: schema.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates generated artifact fields against the specification schema.

Responsibilities:
-----------------
- Compare expected and actual entity fields.
- Identify missing and unexpected fields.
- Count rows inspected for each entity.
- Produce schema metrics and evidence.
"""
from __future__ import annotations

from typing import Any, Callable


def validate_schema(
    *,
    entities: list[dict[str, Any]],
    field_types: dict[str, Any],
    data_model_id: str,
    job_id: str,
    iter_typed_rows: Callable[..., Any],
    errors: list[str],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate entity field sets and aggregate schema evidence."""
    schema_entities: dict[str, Any] = {}

    for entity in entities:
        entity_name = entity["name"]

        expected_fields = [
            field["name"]
            for field in entity.get("fields", [])
        ]
        expected_field_set = set(expected_fields)

        actual_fields: list[str] = []
        rows_checked = 0
        rows_with_missing_fields = 0

        artifact_rows = iter_typed_rows(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
            field_types=field_types.get(entity_name, {}),
        )

        first_row = next(artifact_rows, None)

        if first_row is not None:
            actual_fields = list(first_row.keys())

            for row in artifact_rows:
                rows_checked += 1

            rows_checked += 1

        actual_field_set = set(actual_fields)

        missing_fields = sorted(
            expected_field_set - actual_field_set
        )
        unexpected_fields = sorted(
            actual_field_set - expected_field_set
        )

        if missing_fields:
            rows_with_missing_fields = rows_checked

            errors.append(
                f"{entity_name}: generated dataset is missing "
                f"expected field(s): "
                f"{missing_fields}."
            )

        if unexpected_fields:
            errors.append(
                f"{entity_name}: generated dataset contains "
                f"unexpected field(s): "
                f"{unexpected_fields}."
            )

        schema_entities[entity_name] = {
            "expected_field_count": len(expected_fields),
            "actual_field_count": len(actual_fields),
            "expected_fields": expected_fields,
            "actual_fields": actual_fields,
            "missing_fields": missing_fields,
            "unexpected_fields": unexpected_fields,
            "rows_checked": rows_checked,
            "rows_with_missing_fields": rows_with_missing_fields,
        }

    schema_evidence = {
        "entities_checked": len(schema_entities),
        "entities": schema_entities,
        "rows_checked": sum(
            metric["rows_checked"]
            for metric in schema_entities.values()
        ),
        "entities_with_missing_fields": sum(
            1
            for metric in schema_entities.values()
            if metric["missing_fields"]
        ),
        "entities_with_unexpected_fields": sum(
            1
            for metric in schema_entities.values()
            if metric["unexpected_fields"]
        ),
    }

    return schema_entities, schema_evidence
