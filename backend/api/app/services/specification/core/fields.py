"""
Specification Field Operations

Author:
-------
Ranjoy Sen

Purpose:
--------
Implement field creation and update operations for specification entities.

Responsibilities:
-----------------
- Create fields on existing specification entities.
- Update field definitions while preserving validation behavior.
- Persist field changes and record the corresponding activity.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.models.specification_field_model import (
    CreateFieldRequest,
    UpdateFieldRequest,
)
from app.constants.activity import ActivityType

from app.services.specification.core.context import SpecificationDomainService


class FieldService(SpecificationDomainService):
    """Implement focused specification domain operations."""

    def create_field(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        request: CreateFieldRequest,
    ) -> dict[str, Any] | None:
        """Create and persist a field in an existing entity."""
        with self._specification_repository.transaction(data_model_id):

            specification = self.get_specification(
                data_model_id=data_model_id,
            )

            if specification is None:
                return None

            entities = specification.setdefault(
                "entities",
                [],
            )

            entity = next(
                (
                    item
                    for item in entities
                    if item.get("name") == entity_name
                ),
                None,
            )

            if entity is None:
                raise ValueError(
                    f"Unknown entity: {entity_name}"
                )

            fields = entity.setdefault(
                "fields",
                [],
            )

            if any(
                field.get("name") == request.name
                for field in fields
            ):
                raise ValueError(
                    f"Field already exists: {entity_name}.{request.name}"
                )

            field: dict[str, Any] = {
                "name": request.name,
                "type": request.type,
            }

            if request.identity is not None:
                field["identity"] = request.identity.model_dump(
                    exclude_none=True,
                )

            if request.generation is not None:
                field["generation"] = request.generation.model_dump(
                    exclude_none=True,
                )

            candidate = deepcopy(specification)

            candidate_entity = next(
                item
                for item in candidate["entities"]
                if item.get("name") == entity_name
            )

            candidate_entity.setdefault(
                "fields",
                [],
            ).append(field)

            # The first identity field establishes the entity identity.
            # Never replace an identity that has already been defined.
            if request.identity is not None:
                current_identity = candidate_entity.get("identity") or {}
                current_identity_fields = (
                    current_identity.get("fields", [])
                    if isinstance(current_identity, dict)
                    else []
                )

                if not current_identity_fields:
                    candidate_entity["identity"] = {
                        "fields": [request.name],
                    }

            self._validate_candidate_specification(candidate)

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
                    activity_type=ActivityType.FIELD_ADDED,
                    title="Field added",
                    description=(
                        f"Added field '{entity_name}.{request.name}'"
                    ),
                    data_model_id=data_model_id,
                    metadata={
                        "entity_name": entity_name,
                        "field_name": request.name,
                        "field_type": request.type,
                    },
                )

            return field

    def update_field(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        field_name: str,
        request: UpdateFieldRequest,
    ) -> dict[str, Any] | None:
        """Update an existing field and record its actual changes."""
        with self._specification_repository.transaction(data_model_id):

            specification = self.get_specification(
                data_model_id=data_model_id,
            )

            if specification is None:
                return None

            entity = next(
                (
                    item
                    for item in specification.get("entities", [])
                    if item.get("name") == entity_name
                ),
                None,
            )

            if entity is None:
                raise ValueError(f"Unknown entity: {entity_name}")

            field = next(
                (
                    item
                    for item in entity.get("fields", [])
                    if item.get("name") == field_name
                ),
                None,
            )

            if field is None:
                raise ValueError(
                    f"Unknown field: {entity_name}.{field_name}"
                )

            updates = request.model_dump(exclude_unset=True)
            candidate = deepcopy(specification)

            candidate_entity = next(
                item
                for item in candidate["entities"]
                if item.get("name") == entity_name
            )

            candidate_field = next(
                item
                for item in candidate_entity.get("fields", [])
                if item.get("name") == field_name
            )

            changes: list[dict[str, Any]] = []

            for key, value in updates.items():
                if key in {"identity", "generation"} and value is not None:
                    value = (
                        value.model_dump(exclude_none=True)
                        if hasattr(value, "model_dump")
                        else value
                    )

                previous_value = deepcopy(candidate_field.get(key))

                if previous_value == value:
                    continue

                changes.append(
                    {
                        "field": key,
                        "from": previous_value,
                        "to": deepcopy(value),
                    }
                )
                candidate_field[key] = value

            if not changes:
                return candidate_field

            self._validate_candidate_specification(candidate)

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
                    activity_type=ActivityType.FIELD_UPDATED,
                    title="Field updated",
                    description=(
                        f"Updated field "
                        f"'{entity_name}.{candidate_field.get('name', field_name)}'"
                    ),
                    data_model_id=data_model_id,
                    metadata={
                        "entity_name": entity_name,
                        "field_name": field_name,
                        "changes": changes,
                    },
                )

            return candidate_field
