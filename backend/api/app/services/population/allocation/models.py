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

@dataclass(frozen=True)
class PopulationAllocation:
    target: int
    driver: str
    populations: dict[str, int]
    fixed_total: int
    unaffected_total: int
    scalable_total: int
    allocated_total: int
    affected_entities: tuple[str, ...]
    feasible_target: bool
    reason: str | None = None
    status: str = "UNRESOLVED"
    diagnostics: tuple[str, ...] = ()


def _build_allocation_result(
    *,
    target: int,
    driver: str,
    populations: dict[str, int],
    counts: dict[str, int],
    fixed_total: int,
    scalable: list[str],
    affected: tuple[str, ...],
    status: str,
    reason: str | None,
    diagnostics: tuple[str, ...] = (),
) -> PopulationAllocation:
    complete = {
        name: populations.get(name, counts[name])
        for name in sorted(counts)
    }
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
        feasible_target=(status == "FEASIBLE" and allocated == target),
        reason=reason,
        status=status,
        diagnostics=diagnostics,
    )
