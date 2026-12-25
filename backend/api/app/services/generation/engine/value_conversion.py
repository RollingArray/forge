"""File: value_conversion.py

Generation Value Conversion

Author:
-------
Ranjoy Sen

Purpose:
--------
Converts serialized generation artifact values into their FORGE field types.

Responsibilities:
-----------------
- Convert serialized values according to declared field types.
- Validate and normalize decimal artifact values.
- Preserve supported integer, identifier, boolean, and string values.
"""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes

from decimal import Decimal, InvalidOperation
from typing import Any


def convert_value(
    value: Any,
    field_type: Any,
) -> Any:
    """Convert a serialized artifact value to its FORGE field type."""

    if value is None:
        return None

    normalized_type = str(
        field_type or specification_codes.FIELD_TYPE_STRING
    ).strip().upper()

    if normalized_type == specification_codes.FIELD_TYPE_DECIMAL:
        if isinstance(value, Decimal):
            return value

        if not isinstance(value, str):
            raise ValueError(
                "DECIMAL artifact values must be decimal strings."
            )

        try:
            decimal_value = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError(
                f"Invalid DECIMAL value {value!r}."
            ) from exc

        if not decimal_value.is_finite():
            raise ValueError(
                f"DECIMAL value must be finite: {value!r}."
            )

        return decimal_value

    if not isinstance(value, str):
        return value

    if normalized_type in {specification_codes.FIELD_TYPE_INTEGER, specification_codes.FIELD_TYPE_IDENTIFIER}:
        return int(value)

    if normalized_type == specification_codes.FIELD_TYPE_BOOLEAN:
        normalized_value = value.strip().lower()

        if normalized_value == "true":
            return True

        if normalized_value == "false":
            return False

        raise ValueError(
            f"Invalid BOOLEAN value {value!r}."
        )

    return value
