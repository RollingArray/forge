"""Population constraint analysis domain models.

Author:
-------
Ranjoy Sen

Purpose:
--------
Define typed domain models used by structural population constraint analysis.

Responsibilities:
-----------------
- Represent declared entity populations and foreign-key dependencies.
- Represent local and foreign-key-backed identity components.
- Represent derived identity capacities and population constraints.
- Represent relationship analysis results and aggregate analysis state.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class PopulationDefinition:
    entity: str
    count: int | None
    scaling: str


@dataclass(frozen=True)
class ForeignKeyDependency:
    name: str
    child_entity: str
    child_fields: tuple[str, ...]
    parent_entity: str
    parent_fields: tuple[str, ...]


@dataclass(frozen=True)
class IdentityComponent:
    kind: str
    fields: tuple[str, ...]
    parent_entity: str | None = None
    parent_fields: tuple[str, ...] = ()
    capacity: int | None = None


@dataclass(frozen=True)
class IdentityCapacity:
    entity: str
    components: tuple[IdentityComponent, ...]
    finite_multiplier: int
    parent_entities: tuple[str, ...]
    unbounded: bool
    supported: bool


@dataclass(frozen=True)
class PopulationConstraint:
    """A necessary population-level constraint."""

    kind: str
    entity: str
    related_entities: tuple[str, ...] = ()
    multiplier: int = 1
    relationship: str | None = None
    reason: str | None = None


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


@dataclass
class ConstraintAnalysis:
    populations: list[PopulationDefinition] = field(default_factory=list)
    foreign_key_dependencies: list[ForeignKeyDependency] = field(default_factory=list)
    identity_capacities: list[IdentityCapacity] = field(default_factory=list)
    relationships: list[RelationshipAnalysis] = field(default_factory=list)
    population_constraints: list[PopulationConstraint] = field(
        default_factory=list
    )
    diagnostics: list[dict[str, str]] = field(default_factory=list)

    @property
    def structurally_valid(self) -> bool:
        return not any(
            item["severity"] == "ERROR"
            for item in self.diagnostics
        )

    @property
    def allocation_supported(self) -> bool:
        if not self.structurally_valid:
            return False

        return (
            all(capacity.supported for capacity in self.identity_capacities)
            and all(
                relationship.status == "MAPPED"
                for relationship in self.relationships
            )
        )

    @property
    def generation_guaranteed(self) -> bool:
        if not self.structurally_valid:
            return False

        return all(
            relationship.status == "MAPPED"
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
