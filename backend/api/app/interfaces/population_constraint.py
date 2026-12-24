"""
File: population_constraint.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent a constraint applied to population planning.
- Carry the constraint definition and relevant metadata.
- Provide typed constraint data for analysis and planning.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PopulationConstraint:
    """A necessary population-level constraint."""

    kind: str
    entity: str
    related_entities: tuple[str, ...] = ()
    multiplier: int = 1
    relationship: str | None = None
    reason: str | None = None
