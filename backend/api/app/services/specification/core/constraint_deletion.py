"""
Specification Constraint Deletion

Author:
-------
Ranjoy Sen

Purpose:
--------
Implement deletion of constraints from the canonical specification.

Responsibilities:
-----------------
- Locate the requested constraint in the canonical specification.
- Remove the constraint while preserving the remaining specification structure.
- Persist the deletion and record the corresponding activity.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.constants.activity import ActivityType

from app.services.specification.core.context import SpecificationDomainService


class ConstraintDeletionService(SpecificationDomainService):
    """Implement focused specification domain operations."""

    def delete_constraint(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: dict[str, Any],
    ) -> bool:
        """Delete an existing deterministic field constraint."""
        with self._specification_repository.transaction(data_model_id):

            specification = self.get_specification(
                data_model_id=data_model_id,
            )

            if specification is None:
                return False

            constraints = specification.setdefault(
                "constraints",
                [],
            )

            index = next(
                (
                    index
                    for index, constraint in enumerate(constraints)
                    if constraint == request
                ),
                None,
            )

            if index is None:
                return False

            candidate = deepcopy(specification)
            deleted = candidate["constraints"].pop(index)

            self._specification_repository.save(
                data_model_id=data_model_id,
                specification=candidate,
            )

            data_model = self._data_model_repository.get_by_id_any(
                data_model_id=data_model_id,
            )

            if data_model is not None:
                self._activity_service.record(
                    owner_user_id=data_model.owner_user_id,
                    actor_user_id=actor_user_id,
                    activity_type=ActivityType.CONSTRAINT_DELETED,
                    title="Constraint deleted",
                    description=(
                        f"Deleted constraint on "
                        f"'{deleted.get('entity')}.{deleted.get('field')}'"
                    ),
                    data_model_id=data_model_id,
                    metadata=deleted,
                )

            return True
