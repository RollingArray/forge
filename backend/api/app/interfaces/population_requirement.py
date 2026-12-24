"""
File: population_requirement.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent a population requirement for an entity.
- Carry the target and relevant requirement context.
- Provide typed requirement data to allocation services.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PopulationRequirement:
    """A minimum population requirement derived from a relationship."""

    entity: str
    minimum: int
    relationship: str
    reason: str
