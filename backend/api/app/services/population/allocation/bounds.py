"""File: bounds.py

Population Allocation Bound Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate derived population bounds before integer allocation.

Responsibilities:
-----------------
- Detect contradictory bounds for SCALABLE entities.
- Verify FIXED populations against derived minimums.
- Verify FIXED populations against derived maximums.
"""

from __future__ import annotations

from typing import Any


def contradictory_population_bounds(
    scalable: list[str],
    minimums: dict[str, int],
    maximums: dict[str, int | None],
) -> list[tuple[str, int, int]]:
    return [
        (name, minimums[name], maximums[name])
        for name in scalable
        if (
            maximums.get(name) is not None
            and minimums[name] > maximums[name]
        )
    ]


def fixed_population_bound_violations(
    fixed: list[str],
    counts: dict[str, int],
    minimum_plan: Any,
    maximum_plan: Any,
) -> list[str]:
    violations: list[str] = []

    for name in fixed:
        count = counts[name]

        minimum = minimum_plan.minimums.get(name)
        maximum = maximum_plan.maximums.get(name)

        if minimum is not None and count < minimum:
            violations.append(
                f"FIXED entity {name} has {count:,} rows, below its "
                f"derived minimum of {minimum:,}."
            )

        if maximum is not None and count > maximum:
            violations.append(
                f"FIXED entity {name} has {count:,} rows, above its "
                f"derived maximum of {maximum:,}."
            )

    return violations
