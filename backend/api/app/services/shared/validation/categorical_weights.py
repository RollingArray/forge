"""
File: categorical_weights.py
Categorical Weight Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate weighted categorical generation configuration.

Responsibilities:
-----------------
- Validate weight list structure and alignment.
- Reject negative, non-finite and invalid weights.
- Require at least one positive weight.
"""

from typing import Any

from app.services.shared.numeric.number_validation import finite_decimal


def validate_categorical_weights(
    values: Any,
    weights: Any,
) -> list[str]:
    """Validate categorical weights against their configured values."""
    if not isinstance(values, list) or not values:
        return ["CATEGORICAL weights require a non-empty values list."]

    if not isinstance(weights, list) or len(weights) != len(values):
        return [
            "CATEGORICAL weights must be a list matching the values list length."
        ]

    numeric_weights = [finite_decimal(weight) for weight in weights]

    if any(
        weight is None or weight < 0
        for weight in numeric_weights
    ):
        return [
            "CATEGORICAL weights must contain finite non-negative numbers."
        ]

    if not any(weight > 0 for weight in numeric_weights):
        return [
            "CATEGORICAL weights must contain at least one positive value."
        ]

    return []

