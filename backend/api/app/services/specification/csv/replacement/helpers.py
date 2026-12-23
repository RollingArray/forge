"""
specification_csv_replacement_helpers.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide shared CSV replacement conversion helpers.

Responsibilities:
-----------------
- Create stable keys for replacement records.
- Parse and validate replacement metadata.
- Convert JSON-valued CSV cells.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from app.services.specification.csv.replacement.errors import _SpecificationCsvConversionError
from app.services.shared.relationships.endpoint import (
    normalize_foreign_key_mappings,
    resolve_relationship_mapping,
)

class ReplacementHelpersMixin:
    @staticmethod
    def _record_key(values: list[Any]) -> str:
        return json.dumps(
            values,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )

    def _metadata_object(value: str, row_number: int) -> dict[str, Any]:
        if not value.strip():
            return {}
        try:
            metadata = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Row {row_number}: metadata_json must contain valid JSON."
            ) from exc
        if not isinstance(metadata, dict):
            raise ValueError(
                f"Row {row_number}: metadata_json must be a JSON object."
            )
        return metadata

    @staticmethod
    def _json_value(value: str, column: str, row_number: int) -> Any:
        try:
            return json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Row {row_number}: {column} must contain valid JSON."
            ) from exc
