"""
File: identity_component.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent a component of an entity identity definition.
- Carry identity metadata used by population analysis.
- Provide typed identity information to planning services.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class IdentityComponent:
    kind: str
    fields: tuple[str, ...]
    parent_entity: str | None = None
    parent_fields: tuple[str, ...] = ()
    capacity: int | None = None
