"""
File: capacity_limit.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent an upper capacity boundary for population planning.
- Carry the capacity limit and its associated context.
- Provide a typed contract for capacity validation.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CapacityLimit:
    """A maximum population supported by available relationship keys."""

    entity: str
    maximum: int
    relationship: str
    reason: str
