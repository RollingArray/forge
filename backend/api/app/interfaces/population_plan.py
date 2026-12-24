"""
File: population_plan.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent a planned population allocation across entities.
- Carry planning requirements and relationship analysis.
- Provide a stable contract between planning stages.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.interfaces.capacity_limit import CapacityLimit
from app.interfaces.capacity_requirement import CapacityRequirement
from app.interfaces.entity_population import EntityPopulation
from app.interfaces.population_feasibility import PopulationFeasibility
from app.interfaces.population_requirement import PopulationRequirement


@dataclass(frozen=True)
class PopulationPlan:
    """Complete population planning result."""

    populations: dict[str, EntityPopulation]
    relationship_requirements: list[PopulationRequirement]
    capacity_requirements: list[CapacityRequirement]
    capacity_limits: list[CapacityLimit]
    minimums: dict[str, int]
    maximums: dict[str, int]
    feasibility: dict[str, PopulationFeasibility]
