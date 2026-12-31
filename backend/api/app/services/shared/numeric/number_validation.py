"""
File: number_validation.py
Shared Numeric Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide reusable numeric validation helpers.

Responsibilities:
-----------------
- Convert supported inputs into finite Decimal values.
- Reject booleans, nulls and invalid numeric representations.
- Provide a reusable conversion contract for validation modules.
"""

from decimal import Decimal, InvalidOperation
from typing import Any


def finite_decimal(value: Any) -> Decimal | None:
    """Return a finite decimal value, excluding booleans and invalid inputs."""
    if isinstance(value, bool) or value is None:
        return None

    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None

    return number if number.is_finite() else None

