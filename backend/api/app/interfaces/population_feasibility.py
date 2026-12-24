"""
File: population_feasibility.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent the feasibility outcome of population planning.
- Expose findings used to explain feasibility decisions.
- Provide typed feasibility data to resolution services.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.population_status_model import PopulationStatus


@dataclass(frozen=True)
class PopulationFeasibility:
    """Feasibility result for one entity population."""

    entity: str
    requested: int | None
    minimum_feasible: int | None
    maximum_feasible: int | None
    status: PopulationStatus
    reason: str | None = None
    recommendation: str | None = None
