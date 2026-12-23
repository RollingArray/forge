"""Tests for canonical relationship resolution outcomes."""

import json
from dataclasses import asdict

from app.models.relationship_resolution_status_model import (
    RelationshipResolutionStatus,
)
from app.services.shared.relationships.endpoint import (
    ForeignKeyMapping,
    resolve_relationship_mapping,
)
from app.services.shared.relationships.endpoint import (
    RelationshipResolutionStatus as FacadeResolutionStatus,
)


def _relationship(
    relationship_type="MANY_TO_ONE",
    source=None,
    target=None,
):
    return {
        "type": relationship_type,
        "source": source or {"entity": "Child", "fields": ["parent_id"]},
        "target": target or {"entity": "Parent", "fields": ["id"]},
    }


def _foreign_key():
    return ForeignKeyMapping(
        name="FK_CHILD_PARENT",
        child_entity="Child",
        child_fields=("parent_id",),
        parent_entity="Parent",
        parent_fields=("id",),
    )


def test_mapped_relationship_returns_typed_status():
    result = resolve_relationship_mapping(
        _relationship(),
        (_foreign_key(),),
    )

    assert result.status is RelationshipResolutionStatus.MAPPED
    assert result.status == "MAPPED"
    assert result.is_mapped
    assert result.foreign_key == _foreign_key()


def test_invalid_relationship_returns_typed_status():
    result = resolve_relationship_mapping(None, ())

    assert result.status is RelationshipResolutionStatus.INVALID
    assert result.status == "INVALID"
    assert not result.is_mapped


def test_unsupported_relationship_returns_typed_status():
    result = resolve_relationship_mapping(
        _relationship(relationship_type="MANY_TO_MANY"),
        (),
    )

    assert result.status is RelationshipResolutionStatus.UNSUPPORTED
    assert result.status == "UNSUPPORTED"
    assert not result.is_mapped


def test_unmapped_relationship_returns_typed_status():
    result = resolve_relationship_mapping(
        _relationship(),
        (),
    )

    assert result.status is RelationshipResolutionStatus.UNMAPPED
    assert result.status == "UNMAPPED"
    assert not result.is_mapped


def test_resolution_status_remains_string_compatible():
    result = resolve_relationship_mapping(
        _relationship(),
        (_foreign_key(),),
    )

    # StrEnum preserves the existing serialized API representation.
    assert json.loads(json.dumps(asdict(result)))["status"] == "MAPPED"


def test_compatibility_facade_exports_status_enum():
    assert FacadeResolutionStatus is RelationshipResolutionStatus
