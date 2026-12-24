"""File: models.py

Population Allocation Result Models

Author:
-------
Ranjoy Sen

Purpose:
--------
Define population allocation results and centralize result construction.

Responsibilities:
-----------------
- Define the immutable population allocation result model.
- Complete population maps using declared entity counts.
- Calculate allocation totals and feasibility.
- Preserve allocation status, reasons, and diagnostics.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.interfaces.population_allocation import PopulationAllocation
from app.models.population_allocation_status_model import (
    PopulationAllocationStatus,
)


@dataclass(frozen=True)
class AllocationResult:
    """Result of a population allocation attempt."""

    target: int
    populations: dict[str, int]
    allocated_total: int
    minimum_total: int
    maximum_total: int | None
    feasible: bool
    reason: str | None = None
    status: PopulationAllocationStatus = PopulationAllocationStatus.UNRESOLVED


def _build_allocation_result(
    *,
    target: int,
    driver: str,
    populations: dict[str, int],
    counts: dict[str, int],
    fixed_total: int,
    scalable: list[str],
    affected: tuple[str, ...],
    status: PopulationAllocationStatus,
    reason: str | None,
    diagnostics: tuple[str, ...] = (),
) -> PopulationAllocation:
    complete = {name: populations.get(name, counts[name]) for name in sorted(counts)}
    allocated = sum(complete.values())

    return PopulationAllocation(
        target=target,
        driver=driver,
        populations=complete,
        fixed_total=fixed_total,
        unaffected_total=0,
        scalable_total=sum(complete[name] for name in scalable),
        allocated_total=allocated,
        affected_entities=affected,
        feasible_target=(
            status == PopulationAllocationStatus.FEASIBLE and allocated == target
        ),
        reason=reason,
        status=status,
        diagnostics=diagnostics,
    )
