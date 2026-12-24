"""
File: relationship_analysis.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent relationship analysis for population planning.
- Expose dependency information between related entities.
- Provide relationship findings to planning and validation.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RelationshipAnalysis:
    source: str
    target: str
    relationship_type: str
    source_participation: str
    target_participation: str
    status: str
    fk_name: str | None = None
    fk_direction: str | None = None
    child_entity: str | None = None
    parent_entity: str | None = None
    requires_generation_validation: bool = True
    reason: str | None = None
