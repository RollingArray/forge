"""
File: constraint_analysis.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent the outcome of population constraint analysis.
- Expose structural and allocation support findings.
- Provide derived support properties and dictionary output.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from app.models.relationship_resolution_status_model import RelationshipResolutionStatus
from app.interfaces.foreign_key_dependency import ForeignKeyDependency
from app.interfaces.identity_capacity import IdentityCapacity
from app.interfaces.population_constraint import PopulationConstraint
from app.interfaces.population_definition import PopulationDefinition
from app.interfaces.relationship_analysis import RelationshipAnalysis


@dataclass
class ConstraintAnalysis:
    populations: list[PopulationDefinition] = field(default_factory=list)
    foreign_key_dependencies: list[ForeignKeyDependency] = field(default_factory=list)
    identity_capacities: list[IdentityCapacity] = field(default_factory=list)
    relationships: list[RelationshipAnalysis] = field(default_factory=list)
    population_constraints: list[PopulationConstraint] = field(default_factory=list)
    diagnostics: list[dict[str, str]] = field(default_factory=list)

    @property
    def structurally_valid(self) -> bool:
        return not any(item["severity"] == "ERROR" for item in self.diagnostics)

    @property
    def allocation_supported(self) -> bool:
        if not self.structurally_valid:
            return False

        return all(capacity.supported for capacity in self.identity_capacities) and all(
            relationship.status == RelationshipResolutionStatus.MAPPED for relationship in self.relationships
        )

    @property
    def generation_guaranteed(self) -> bool:
        if not self.structurally_valid:
            return False

        return all(
            relationship.status == RelationshipResolutionStatus.MAPPED
            and not relationship.requires_generation_validation
            for relationship in self.relationships
        )

    @property
    def supported(self) -> bool:
        """Backward-compatible alias for structural validity."""
        return self.structurally_valid

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["structurally_valid"] = self.structurally_valid
        result["allocation_supported"] = self.allocation_supported
        result["generation_guaranteed"] = self.generation_guaranteed
        result["supported"] = self.supported
        return result
