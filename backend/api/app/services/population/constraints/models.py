"""
File: models.py
Title: FORGE Population Constraint Compatibility Facade

Author:
-------
Ranjoy Sen

Purpose:
--------
Preserve the public import path for population constraint interfaces.

Responsibilities:
-----------------
- Re-export population constraint and analysis interface types.
- Maintain compatibility with existing population service imports.
- Keep interface definitions centralized under app.interfaces.
"""

from app.interfaces.constraint_analysis import ConstraintAnalysis
from app.interfaces.foreign_key_dependency import ForeignKeyDependency
from app.interfaces.identity_capacity import IdentityCapacity
from app.interfaces.identity_component import IdentityComponent
from app.interfaces.population_constraint import PopulationConstraint
from app.interfaces.population_definition import PopulationDefinition
from app.interfaces.relationship_analysis import RelationshipAnalysis

__all__ = [
    "PopulationDefinition",
    "ForeignKeyDependency",
    "IdentityComponent",
    "IdentityCapacity",
    "PopulationConstraint",
    "RelationshipAnalysis",
    "ConstraintAnalysis",
]
