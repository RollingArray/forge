"""
File: population_definition.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent a population definition for an entity.
- Capture the inputs used to determine target population.
- Provide a stable contract for population planning.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PopulationDefinition:
    entity: str
    count: int | None
    scaling: str
