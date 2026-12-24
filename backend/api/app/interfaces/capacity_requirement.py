"""
File: capacity_requirement.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent the capacity required by a population plan.
- Carry the entity and required capacity information.
- Provide a typed input for capacity evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CapacityRequirement:
    """A minimum population requirement derived from key capacity."""

    entity: str
    minimum: int
    relationship: str
    reason: str
