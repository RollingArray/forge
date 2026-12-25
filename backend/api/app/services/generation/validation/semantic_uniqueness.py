"""
File: semantic_uniqueness.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates semantic UNIQUE fields against committed generated rows.

Responsibilities:
-----------------
- Identify semantic UNIQUE fields.
- Scan committed typed artifact rows.
- Detect duplicate and missing values.
- Record evaluation metrics and read failures.
"""
from __future__ import annotations

from typing import Any, Callable

from app.constants.specification_vocabulary import (
    SEMANTIC_MODE_UNIQUE,
    STRING_GENERATOR_SEMANTIC,
)


def validate_semantic_uniqueness(
    *,
    entities: list[dict[str, Any]],
    field_types: dict[str, Any],
    data_model_id: str,
    job_id: str,
    iter_typed_rows: Callable[..., Any],
) -> dict[str, Any]:
    """Evaluate semantic UNIQUE fields using committed artifact rows."""
    semantic_unique_metrics: dict[str, Any] = {}

    for entity in entities:
        entity_name = entity.get("name")
        fields = entity.get("fields", [])

        if not isinstance(entity_name, str) or not isinstance(fields, list):
            continue

        for field in fields:
            if not isinstance(field, dict):
                continue

            field_name = field.get("name")
            generation = field.get("generation") or {}

            if not isinstance(generation, dict):
                continue

            if generation.get("generator") != STRING_GENERATOR_SEMANTIC:
                continue

            parameters = generation.get("parameters") or {}
            if not isinstance(parameters, dict):
                continue

            mode = parameters.get("mode")
            if not isinstance(mode, str) or mode.strip().upper() != SEMANTIC_MODE_UNIQUE:
                continue

            field_id = f"{entity_name}.{field_name}"
            seen_values: dict[str, int] = {}
            duplicate_count = 0
            missing_value_count = 0
            rows_checked = 0
            evaluation_error = None

            if not isinstance(field_name, str) or not field_name.strip():
                evaluation_error = "Semantic UNIQUE field has an invalid name."
            else:
                try:
                    for row_number, row in enumerate(
                        iter_typed_rows(
                            data_model_id=data_model_id,
                            job_id=job_id,
                            entity_name=entity_name,
                            field_types=field_types.get(entity_name, {}),
                        ),
                        start=1,
                    ):
                        rows_checked += 1

                        if field_name not in row:
                            missing_value_count += 1
                            continue

                        value = row[field_name]
                        if value is None:
                            missing_value_count += 1
                            continue

                        normalized = str(value).strip().casefold()
                        if not normalized:
                            missing_value_count += 1
                            continue

                        if normalized in seen_values:
                            duplicate_count += 1
                        else:
                            seen_values[normalized] = row_number

                except Exception as exc:
                    evaluation_error = (
                        f"Unable to evaluate committed semantic values: {exc}"
                    )

            metric = {
                "entity": entity_name,
                "field": field_name,
                "rows_checked": rows_checked,
                "unique_values": len(seen_values),
                "duplicate_count": duplicate_count,
                "missing_value_count": missing_value_count,
                "evaluation_error": evaluation_error,
            }
            semantic_unique_metrics[field_id] = metric

    return semantic_unique_metrics
