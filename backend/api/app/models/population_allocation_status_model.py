"""File: population_allocation_status_model.py

Population Allocation Status Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define canonical outcomes for population allocation operations.

Responsibilities:
-----------------
- Represent feasible population allocations.
- Identify proven infeasible allocation requests.
- Identify allocation requests that remain unresolved.
"""

from enum import StrEnum


class PopulationAllocationStatus(StrEnum):
    """Canonical outcomes produced by population allocation."""

    UNRESOLVED = "UNRESOLVED"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
