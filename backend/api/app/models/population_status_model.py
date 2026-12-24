"""
File: population_status_model.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Define the lifecycle statuses of entity population planning.
- Distinguish feasible, infeasible, automatic and unresolved states.
- Provide stable domain values to population services.
"""

from enum import Enum


class PopulationStatus(str, Enum):
    """Current feasibility state of an entity population."""

    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    AUTO = "AUTO"
    UNRESOLVED = "UNRESOLVED"
