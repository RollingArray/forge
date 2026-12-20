"""
context.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Hold mutable state shared by specification merge stages.

Responsibilities:
-----------------
- Store the candidate specification and converted CSV data.
- Track additions, existing entries, conflicts, and issues.
- Track duplicate keys and identity membership.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class MergeContext:
    candidate: dict[str, Any]
    converted: dict[str, Any]
    additions: list[dict[str, Any]]
    already_present: list[dict[str, Any]]
    conflicts: list[dict[str, Any]]
    issues: list[dict[str, Any]]
    seen_entities: set[str]
    seen_fields: set[tuple[str, str]]
    seen_foreign_keys: set[str]
    seen_relationships: set[Any]
    seen_constraints: set[str]
    identity_positions: dict[str, dict[int, str]] = field(default_factory=dict)
    identity_members: dict[str, set[str]] = field(default_factory=dict)
