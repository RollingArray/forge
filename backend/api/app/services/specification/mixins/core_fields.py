"""
Specification Field Facade Mixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose stable facade methods for specification field operations.

Responsibilities:
-----------------
- Delegate field creation and updates to the field domain service.
- Delegate field deletion to the field deletion service.
- Preserve the established public method signatures and return contracts.
"""
from __future__ import annotations

from typing import Any

from app.models.specification_field_model import (
    CreateFieldRequest,
    UpdateFieldRequest,
)

class FieldFacadeMixin:
    """Expose stable public operations for one specification domain."""

    def create_field(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        request: CreateFieldRequest,
    ) -> dict[str, Any] | None:
        """Create and persist a field in an existing entity."""
        return self._fields.create_field(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            entity_name=entity_name,
            request=request,
        )

    def update_field(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        field_name: str,
        request: UpdateFieldRequest,
    ) -> dict[str, Any] | None:
        """Update an existing field and record its actual changes."""
        return self._fields.update_field(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            entity_name=entity_name,
            field_name=field_name,
            request=request,
        )

    def delete_field(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        field_name: str,
    ) -> dict[str, Any] | None:
        """Delete an existing field when no specification references depend on it."""
        return self._field_deletion.delete_field(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            entity_name=entity_name,
            field_name=field_name,
        )
