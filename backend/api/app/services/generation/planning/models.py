"""File: models.py

Generation Planning Models

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines planning data structures and public generation planning types.

Responsibilities:
-----------------
- Define immutable generation planning data structures.
- Represent foreign-key and relationship dependencies.
- Expose generation plan metadata and ordering.
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from decimal import Decimal

from app.models.relationship_resolution_status_model import RelationshipResolutionStatus
from app.services.shared.validation.field_generation import validate_field_generation
from app.services.shared.dependency.ordering import DependencyCycleError, resolve_dependency_order
from app.services.shared.relationships.endpoint import ForeignKeyMapping, normalize_foreign_key_mappings, parse_relationship_endpoint, resolve_relationship_mapping


class GenerationPlanningError(ValueError):
    """Raised when a FORGE generation plan cannot be built."""

@dataclass(frozen=True)
class ForeignKeyDependency:
    """Dependency created by a foreign-key relationship."""

    foreign_key_name: str
    parent_entity: str
    source_fields: tuple[str, ...]
    target_fields: tuple[str, ...]

@dataclass(frozen=True)
class RelationshipDependency:
    """Relationship semantics between two entities."""

    source_entity: str
    source_fields: tuple[str, ...]
    target_entity: str
    target_fields: tuple[str, ...]
    relationship_type: str
    source_participation: str
    target_participation: str

@dataclass(frozen=True)
class RelationshipGroup:
    """One relationship declaration with its canonical FK resolution."""

    parent_entity: str
    child_entity: str
    parent_fields: tuple[str, ...]
    child_fields: tuple[str, ...]
    relationship_type: str
    parent_participation: str
    child_participation: str
    source_entity: str
    source_fields: tuple[str, ...]
    target_entity: str
    target_fields: tuple[str, ...]
    source_participation: str
    target_participation: str
    resolution_status: RelationshipResolutionStatus
    foreign_key_name: str | None = None
    direction: str | None = None
    resolution_reason: str | None = None

@dataclass(frozen=True)
class ConstraintDefinition:
    """Constraint that must be satisfied during generation."""

    entity: str
    field: str
    operator: str
    value: object

@dataclass(frozen=True)
class GenerationEntityPlan:
    """Generation requirements and FK dependencies for one entity."""

    entity_name: str
    target_rows: int
    dependencies: tuple[ForeignKeyDependency, ...] = ()

    @property
    def is_root(self) -> bool:
        return not self.dependencies

@dataclass(frozen=True)
class GenerationPlan:
    """Generation requirements and model semantics for a specification."""

    entities: tuple[GenerationEntityPlan, ...]
    relationships: tuple[RelationshipDependency, ...] = ()
    relationship_groups: tuple[RelationshipGroup, ...] = ()
    constraints: tuple[ConstraintDefinition, ...] = ()

    @property
    def total_target_rows(self) -> int:
        return sum(entity.target_rows for entity in self.entities)

    @property
    def generation_order(self) -> tuple[str, ...]:
        """Return entities in dependency-safe generation order."""

        entity_names = [
            entity.entity_name for entity in self.entities
        ]
        dependencies = [
            (dependency.parent_entity, entity.entity_name)
            for entity in self.entities
            for dependency in entity.dependencies
        ]

        try:
            return resolve_dependency_order(
                entity_names,
                dependencies,
            )
        except DependencyCycleError as exc:
            unresolved = list(exc.unresolved_entities)
            raise GenerationPlanningError(
                "Unable to resolve FORGE generation dependencies. "
                f"Possible dependency cycle involving: {unresolved}"
            ) from exc
