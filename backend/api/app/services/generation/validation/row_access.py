"""
File: row_access.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides typed row access to generated artifacts.

Responsibilities:
-----------------
- Count rows in generated entity artifacts.
- Iterate over generated rows and convert field values.
- Capture conversion errors with row-level context.
- Preserve raw values when conversion fails.
"""
from __future__ import annotations

from typing import Any, Callable

from app.services.generation.engine.value_conversion import convert_value


def count_rows(
    *,
    artifact_reader: Any,
    data_model_id: str,
    job_id: str,
    entity_name: str,
) -> int:
    return sum(
        1
        for _ in artifact_reader.iter_entity_chunks(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
        )
    )


def iter_typed_rows(
    *,
    artifact_reader: Any,
    data_model_id: str,
    job_id: str,
    entity_name: str,
    field_types: dict[str, Any],
    conversion_errors: dict[
        tuple[str, int, str], dict[str, Any]
    ] | None = None,
    convert: Callable[[Any, Any], Any] = convert_value,
):
    for row_number, row in enumerate(
        artifact_reader.iter_entity_chunks(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
        ),
        start=1,
    ):
        typed_row = {}

        for field_name, value in row.items():
            if isinstance(value, str) and not value.strip():
                value = None

            field_type = field_types.get(field_name)

            try:
                typed_row[field_name] = convert(value, field_type)
            except (TypeError, ValueError) as exc:
                if conversion_errors is None:
                    raise

                conversion_errors[
                    (entity_name, row_number, field_name)
                ] = {
                    "entity": entity_name,
                    "row_number": row_number,
                    "field": field_name,
                    "field_type": field_type,
                    "raw_value": value,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                }
                typed_row[field_name] = value

        yield typed_row
