"""
File: __init__.py
Purpose: Expose population planning operations.

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the public population planning package interface.

Responsibilities:
-----------------
- Expose population plan construction.
- Expose population plan result models.
- Expose population feasibility evaluation.
- Expose population capacity analysis.
"""
from .planner import (
    PopulationPlan,
    build_population_plan,
    has_infeasible_plan,
)
from .feasibility import (
    PopulationFeasibility,
    evaluate_population,
    evaluate_populations,
    has_infeasible_populations,
)
from .capacity import (
    CapacityLimit,
    CapacityRequirement,
)

__all__ = [
    "PopulationPlan",
    "build_population_plan",
    "has_infeasible_plan",
    "PopulationFeasibility",
    "evaluate_population",
    "evaluate_populations",
    "has_infeasible_populations",
    "CapacityLimit",
    "CapacityRequirement",
]
