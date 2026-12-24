"""
File: identity_capacity.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent identity capacity available to an entity.
- Carry the capacity information used during analysis.
- Support identity feasibility evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.interfaces.identity_component import IdentityComponent


@dataclass(frozen=True)
class IdentityCapacity:
    entity: str
    components: tuple[IdentityComponent, ...]
    finite_multiplier: int
    parent_entities: tuple[str, ...]
    unbounded: bool
    supported: bool
