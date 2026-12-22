"""
Specification Foreign-Key Facade Mixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose stable facade methods for specification foreign-key operations.

Responsibilities:
-----------------
- Delegate foreign-key creation to the foreign-key domain service.
- Delegate foreign-key updates to the foreign-key update service.
- Delegate foreign-key deletion while preserving public method signatures.
"""
from __future__ import annotations

from typing import Any

from app.models.specification_foreign_key_model import (
    CreateForeignKeyRequest,
    ExistingForeignKeyRequest,
    UpdateForeignKeyRequest,
)

class ForeignKeyFacadeMixin:
    """Expose stable public operations for one specification domain."""

    def create_foreign_key(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: CreateForeignKeyRequest,
    ) -> dict[str, Any] | None:
        """Create and persist a deterministic foreign key."""
        return self._foreign_keys.create_foreign_key(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            request=request,
        )

    def update_foreign_key(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: UpdateForeignKeyRequest,
    ) -> dict[str, Any] | None:
        """Update an existing deterministic foreign key mapping."""
        return self._foreign_key_updates.update_foreign_key(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            request=request,
        )

    def delete_foreign_key(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: ExistingForeignKeyRequest,
    ) -> dict[str, Any] | None:
        """Delete an existing deterministic foreign key."""
        return self._foreign_keys.delete_foreign_key(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            request=request,
        )
