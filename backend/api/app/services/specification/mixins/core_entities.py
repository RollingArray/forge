"""
Specification Entity Facade Mixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose stable facade methods for specification entity operations.

Responsibilities:
-----------------
- Delegate entity creation and updates to the entity domain service.
- Delegate entity identity changes to the entity lifecycle service.
- Delegate entity deletion while preserving the public facade signatures.
"""
from __future__ import annotations

from typing import Any

from app.models.specification_entity_model import (
    CreateEntityRequest,
    UpdateEntityRequest,
)

class EntityFacadeMixin:
    """Expose stable public operations for one specification domain."""

    def create_entity(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: CreateEntityRequest,
    ) -> dict[str, Any] | None:
        """Create and persist an entity in the canonical specification."""
        return self._entities.create_entity(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            request=request,
        )

    def update_entity(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        request: UpdateEntityRequest,
    ) -> dict[str, Any] | None:
        """Update entity details and population as one logical operation."""
        return self._entities.update_entity(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            entity_name=entity_name,
            request=request,
        )

    def update_entity_identity(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        fields: list[str],
    ) -> dict[str, Any] | None:
        """Define the identity fields for an existing entity."""
        return self._entity_lifecycle.update_entity_identity(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            entity_name=entity_name,
            fields=fields,
        )

    def delete_entity(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
    ) -> bool:
        """Delete an entity when no specification references depend on it."""
        return self._entity_lifecycle.delete_entity(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            entity_name=entity_name,
        )
