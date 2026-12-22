"""
ImportHelpers

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides reusable specification import implementation methods.

Responsibilities:
-----------------
- Implement the assigned specification import operations.
- Reuse shared validation and conversion behavior.
- Preserve existing method signatures and return structures.
"""

from __future__ import annotations

import json
import math
from decimal import Decimal, InvalidOperation
from typing import Any


class ImportHelpersMixin:
    @staticmethod
    def _issue(
        issues: list[dict[str, Any]],
        section: str,
        row: int,
        column: str | None,
        message: str,
    ) -> None:
        issues.append({
            "section": section,
            "row": row,
            "column": column,
            "message": message,
        })

    @staticmethod
    def _required_text(
        values: dict[str, str],
        column: str,
    ) -> str:
        return values.get(column, "").strip()

    @staticmethod
    def _optional_integer(
        value: str,
        *,
        minimum: int | None = None,
    ) -> int | None:
        if not value.strip():
            return None
        if not value.strip().isdigit():
            raise ValueError("must be a whole number.")
        result = int(value.strip())
        if minimum is not None and result < minimum:
            raise ValueError(f"must be at least {minimum}.")
        return result

    @staticmethod
    def _optional_number(value: str) -> int | float | None:
        if not value.strip():
            return None
        try:
            number = Decimal(value.strip())
        except InvalidOperation as exc:
            raise ValueError("must be a numeric value.") from exc
        if not number.is_finite():
            raise ValueError("must be a finite numeric value.")
        if number == number.to_integral_value():
            return int(number)
        result = float(number)
        if not math.isfinite(result):
            raise ValueError("must be a finite numeric value.")
        return result

    @staticmethod
    def _optional_decimal_text(value: str) -> str | None:
        stripped = value.strip()
        if not stripped:
            return None
        try:
            number = Decimal(stripped)
        except InvalidOperation as exc:
            raise ValueError("must be a numeric value.") from exc
        if not number.is_finite():
            raise ValueError("must be a finite numeric value.")
        return stripped

    @staticmethod
    def _json_array(value: str, column: str) -> list[Any]:
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"{column} must contain a valid JSON array."
            ) from exc
        if not isinstance(parsed, list):
            raise ValueError(f"{column} must contain a JSON array.")
        return parsed

    @staticmethod
    def _entity_by_name(
        specification: dict[str, Any],
        name: str,
    ) -> dict[str, Any] | None:
        return next(
            (
                entity
                for entity in specification.get("entities", [])
                if entity.get("name") == name
            ),
            None,
        )

    @staticmethod
    def _field_by_name(
        entity: dict[str, Any],
        name: str,
    ) -> dict[str, Any] | None:
        return next(
            (
                field
                for field in entity.get("fields", [])
                if field.get("name") == name
            ),
            None,
        )

    @staticmethod
    def _record_issue(
        issues: list[dict[str, Any]],
        section: str,
        row: int | None,
        message: str,
        column: str | None = None,
    ) -> None:
        issues.append({
            "section": section,
            "row": row,
            "column": column,
            "message": message,
        })

    @staticmethod
    def _classify(
        bucket: list[dict[str, Any]],
        section: str,
        row: int,
        definition: dict[str, Any],
        message: str,
    ) -> None:
        bucket.append({
            "section": section,
            "row": row,
            "definition": definition,
            "message": message,
        })
