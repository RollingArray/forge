"""
Specification Constraint Facade Mixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose stable facade methods for specification constraint operations.

Responsibilities:
-----------------
- Delegate constraint compatibility checks to the constraint domain service.
- Delegate constraint creation and updates to the constraint domain service.
- Delegate constraint deletion while preserving public method signatures.
"""
from __future__ import annotations

from typing import Any

from app.models.specification_constraint_model import (
    CreateConstraintRequest,
    UpdateConstraintRequest,
)

class ConstraintFacadeMixin:
    """Expose stable public operations for one specification domain."""

    def create_constraint(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: CreateConstraintRequest,
    ) -> dict[str, Any] | None:
        """Create and persist a deterministic field constraint."""
        return self._constraints.create_constraint(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            request=request,
        )

    def update_constraint(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: UpdateConstraintRequest,
    ) -> dict[str, Any] | None:
        """Replace an existing deterministic field constraint."""
        return self._constraints.update_constraint(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            request=request,
        )

    def delete_constraint(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: dict[str, Any],
    ) -> bool:
        """Delete an existing deterministic field constraint."""
        return self._constraint_deletion.delete_constraint(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            request=request,
        )

    def _validate_constraint_compatibility(
        self,
        field: dict[str, Any],
        operator: str,
    ) -> None:
        """Validate that a constraint can be executed for a field."""
        return self._constraints._validate_constraint_compatibility(
            field=field,
            operator=operator,
        )
