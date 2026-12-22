"""
Specification Relationship Facade Mixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose stable facade methods for specification relationship operations.

Responsibilities:
-----------------
- Delegate relationship creation and deletion to the relationship domain service.
- Delegate relationship updates to the relationship update service.
- Preserve the established public method signatures and return contracts.
"""
from __future__ import annotations

from typing import Any

from app.models.specification_relationship_model import (
    CreateRelationshipRequest,
)

class RelationshipFacadeMixin:
    """Expose stable public operations for one specification domain."""

    def create_relationship(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: CreateRelationshipRequest,
    ) -> dict[str, Any] | None:
        """Create a relationship using an existing compatible foreign key."""
        return self._relationships.create_relationship(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            request=request,
        )

    def update_relationship(
        self,
        data_model_id: str,
        actor_user_id: str,
        existing_relationship: dict[str, Any],
        request: CreateRelationshipRequest,
    ) -> dict[str, Any] | None:
        """Update an existing relationship using an existing compatible foreign key."""
        return self._relationship_updates.update_relationship(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            existing_relationship=existing_relationship,
            request=request,
        )

    def delete_relationship(
        self,
        data_model_id: str,
        actor_user_id: str,
        relationship: dict[str, Any],
    ) -> bool:
        """Delete an existing relationship."""
        return self._relationships.delete_relationship(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            relationship=relationship,
        )
