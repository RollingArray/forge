"""Population relationship requirements package.

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose relationship-based population requirement analysis.

Responsibilities:
-----------------
- Represent population requirements derived from relationships.
- Analyze individual relationship population requirements.
- Analyze aggregate population requirements.
- Provide minimum population requirements by entity.
"""

from .requirements import (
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
