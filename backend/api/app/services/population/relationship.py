"""Compatibility facade for population relationship requirements.

Author:
-------
Ranjoy Sen

Purpose:
--------
Preserve the original relationship requirements import path.

Responsibilities:
-----------------
- Re-export population relationship requirement models.
- Preserve relationship analysis operations.
- Maintain compatibility with existing consumers.
"""

from .relationships.requirements import (
    PopulationRequirement,
    analyze_populations,
    analyze_relationship,
    minimum_requirements_by_entity,
)

__all__ = [
    "PopulationRequirement",
    "analyze_relationship",
    "analyze_populations",
    "minimum_requirements_by_entity",
]
