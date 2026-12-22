"""File: allocation_verification.py

Population Allocation Verification

Author:
-------
Ranjoy Sen

Purpose:
--------
Independently verify allocated populations against supported constraints.

Responsibilities:
-----------------
- Verify required parent population dependencies.
- Verify child-to-parent population bounds.
- Verify identity capacity using Cartesian parent keyspaces.
- Report unsupported population constraint types.
"""

from __future__ import annotations

from math import prod
from typing import Any

def _constraint_violations(
    populations: dict[str, int],
    constraints: list[Any],
) -> list[str]:
    """Verify supported necessary population constraints."""

    violations: list[str] = []

    for constraint in constraints:
        kind = constraint.kind
        entity = constraint.entity
        related = tuple(constraint.related_entities)
        value = populations.get(entity, 0)

        if kind == "PARENT_REQUIRED_FOR_POSITIVE_CHILD":
            if value > 0:
                for parent in related:
                    if populations.get(parent, 0) <= 0:
                        violations.append(
                            f"{entity} has {value:,} rows but required parent "
                            f"{parent} has no identity keys."
                        )

        elif kind == "CHILD_AT_LEAST_PARENT":
            if related:
                parent = related[0]
                if value < populations.get(parent, 0):
                    violations.append(
                        f"{entity} must have at least as many rows as {parent}."
                    )

        elif kind == "CHILD_AT_MOST_PARENT":
            if related:
                parent = related[0]
                if value > populations.get(parent, 0):
                    violations.append(
                        f"{entity} cannot exceed the population of {parent}."
                    )

        elif kind == "IDENTITY_CAPACITY":
            capacity = constraint.multiplier * prod(
                populations.get(parent, 0) for parent in related
            )
            if value > capacity:
                violations.append(
                    f"{entity} population {value:,} exceeds its derived "
                    f"identity capacity {capacity:,}."
                )

        else:
            violations.append(f"Unsupported population constraint kind: {kind}.")

    return violations

