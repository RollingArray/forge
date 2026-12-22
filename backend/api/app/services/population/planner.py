"""
File: planner.py
Purpose: Preserve the public population planner import path.

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose the population planning API from its dedicated package.

Responsibilities:
-----------------
- Preserve existing planner imports.
- Expose the population plan result model.
- Expose population plan construction.
- Expose population plan feasibility checks.
"""

from .planning.planner import (
    PopulationPlan,
    build_population_plan,
    has_infeasible_plan,
)

__all__ = [
    "PopulationPlan",
    "build_population_plan",
    "has_infeasible_plan",
]
