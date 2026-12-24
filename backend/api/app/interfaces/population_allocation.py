"""
File: population_allocation.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent a population allocation for an entity.
- Store the allocated population and allocation status.
- Provide a typed allocation result to downstream services.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.population_allocation_status_model import PopulationAllocationStatus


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
    status: PopulationAllocationStatus = PopulationAllocationStatus.UNRESOLVED
    diagnostics: tuple[str, ...] = ()
