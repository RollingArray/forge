"""Structural population constraint analysis package.

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose constraint analysis models and operations for population planning.

Responsibilities:
-----------------
- Export structural population constraint analysis.
- Expose population and identity constraint domain models.
- Provide identity-capacity analysis operations.
- Provide relationship and population constraint derivation.
"""

from .analysis import analyze_specification_constraints
from .identity_capacity import analyze_identity_capacities
from .models import (
    ConstraintAnalysis,
    ForeignKeyDependency,
    IdentityCapacity,
    IdentityComponent,
    PopulationConstraint,
    PopulationDefinition,
    RelationshipAnalysis,
)
from .population import derive_population_constraints
from .relationship_analysis import analyze_relationships

__all__ = [
    "analyze_specification_constraints",
    "analyze_identity_capacities",
    "derive_population_constraints",
    "analyze_relationships",
    "ConstraintAnalysis",
    "ForeignKeyDependency",
    "IdentityCapacity",
    "IdentityComponent",
    "PopulationConstraint",
    "PopulationDefinition",
    "RelationshipAnalysis",
]
