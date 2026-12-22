"""File: execution.py

Population Allocation Execution

Author:
-------
Ranjoy Sen

Purpose:
--------
Execute integer population allocation using derived bounds.

Responsibilities:
-----------------
- Apply driver-specific allocation priority.
- Pass derived minimum and maximum bounds to the solver.
- Preserve fixed populations and supported constraints.
"""

from __future__ import annotations

from typing import Any

from .solver import allocate_integer_populations


def execute_population_allocation(
    *,
    target: int,
    driver: str,
    scalable: list[str],
    minimums: dict[str, int],
    maximums: dict[str, int | None],
    fixed_populations: dict[str, int],
    constraints: list[Any],
) -> Any:
    return allocate_integer_populations(
        target=target,
        minimums=minimums,
        maximums=maximums,
        fixed=fixed_populations,
        priorities={
            name: 2 if name == driver else 1
            for name in scalable
        },
        constraints=constraints,
    )
