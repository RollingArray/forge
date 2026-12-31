"""
File: categorical_distribution_metrics.py
Categorical Distribution Metrics

Author:
-------
Ranjoy Sen

Purpose:
--------
Calculate expected categorical probabilities from specification parameters.

Responsibilities:
-----------------
- Preserve equal distribution when weights are omitted.
- Validate explicitly supplied weights.
- Aggregate duplicate stringified categories.
- Calculate normalized expected probabilities.
"""

from decimal import Decimal, InvalidOperation
from typing import Any


def categorical_expected_probabilities(
    parameters: dict[str, Any],
    values: list[Any],
) -> dict[str, float] | None:
    """Return normalized expected probabilities, or None for invalid weights."""
    if "weights" not in parameters:
        weights = [Decimal("1")] * len(values)
    else:
        raw_weights = parameters["weights"]

        if not isinstance(raw_weights, list) or len(raw_weights) != len(values):
            return None

        try:
            weights = [
                Decimal(str(weight))
                if not isinstance(weight, bool)
                else Decimal("-1")
                for weight in raw_weights
            ]
        except (InvalidOperation, TypeError, ValueError):
            return None

        if (
            any(not weight.is_finite() or weight < 0 for weight in weights)
            or not any(weight > 0 for weight in weights)
        ):
            return None

    configured: dict[str, Decimal] = {}

    for value, weight in zip(values, weights):
        key = str(value)
        configured[key] = configured.get(key, Decimal("0")) + weight

    total = sum(configured.values(), Decimal("0"))
    if total <= 0:
        return None

    return {
        value: float(weight / total)
        for value, weight in configured.items()
    }
