"""File: models.py

Shared Relationship Models

Author:
-------
Ranjoy Sen

Purpose:
--------
Define canonical relationship endpoint and resolution models.

Responsibilities:
-----------------
- Represent single-field and composite endpoints.
- Represent normalized foreign-key mappings.
- Represent relationship resolution results.
"""

from dataclasses import dataclass

from app.models.relationship_resolution_status_model import RelationshipResolutionStatus


@dataclass(frozen=True)
class RelationshipEndpoint:
    entity: str
    fields: tuple[str, ...]

    @property
    def is_composite(self) -> bool:
        return len(self.fields) > 1

    @property
    def reference(self) -> str:
        return f"{self.entity}." + ",".join(self.fields)


@dataclass(frozen=True)
class ForeignKeyMapping:
    """Canonical, ordered representation of a foreign-key mapping."""

    name: str
    child_entity: str
    child_fields: tuple[str, ...]
    parent_entity: str
    parent_fields: tuple[str, ...]


@dataclass(frozen=True)
class RelationshipResolution:
    """Result of resolving one relationship against declared foreign keys."""

    status: RelationshipResolutionStatus
    source: RelationshipEndpoint | None
    target: RelationshipEndpoint | None
    relationship_type: str
    source_participation: str
    target_participation: str
    foreign_key: ForeignKeyMapping | None = None
    direction: str | None = None
    child_entity: str | None = None
    parent_entity: str | None = None
    reason: str | None = None
    diagnostic_code: str | None = None

    @property
    def is_mapped(self) -> bool:
        return self.status == RelationshipResolutionStatus.MAPPED
