"""
Specification Foreign-Key Operations

Author:
-------
Ranjoy Sen

Purpose:
--------
Implement foreign-key creation and deletion for specification entities.

Responsibilities:
-----------------
- Create foreign-key mappings between specification entities.
- Delete foreign keys while maintaining relationship mapping consistency.
- Persist foreign-key changes and record the corresponding activity.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.models.specification_foreign_key_model import (
    CreateForeignKeyRequest,
    ExistingForeignKeyRequest,
    UpdateForeignKeyRequest,
)
from app.constants.activity import ActivityType
from app.services.specification.core.helpers.relationship_helpers import _build_foreign_key_name, _relationship_uses_foreign_key

from app.services.specification.core.context import SpecificationDomainService


class ForeignKeyService(SpecificationDomainService):
    """Implement focused specification domain operations."""

    def create_foreign_key(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: CreateForeignKeyRequest,
    ) -> dict[str, Any] | None:
        """Create and persist a deterministic foreign key."""
        with self._specification_repository.transaction(data_model_id):

            specification = self.get_specification(
                data_model_id=data_model_id,
            )

            if specification is None:
                return None

            entities = specification.get("entities", [])

            source_entity = next(
                (
                    entity
                    for entity in entities
                    if entity.get("name") == request.source_entity
                ),
                None,
            )

            target_entity = next(
                (
                    entity
                    for entity in entities
                    if entity.get("name") == request.target_entity
                ),
                None,
            )

            if source_entity is None:
                raise ValueError(
                    f"Unknown source entity: {request.source_entity}"
                )

            if target_entity is None:
                raise ValueError(
                    f"Unknown target entity: {request.target_entity}"
                )

            if request.source_entity == request.target_entity:
                raise ValueError(
                    "A foreign key must connect two different entities."
                )

            source_fields = source_entity.get("fields", [])

            source_field_names = {
                field.get("name")
                for field in source_fields
                if isinstance(field, dict)
            }

            unknown_source_fields = [
                field_name
                for field_name in request.source_fields
                if field_name not in source_field_names
            ]

            if unknown_source_fields:
                raise ValueError(
                    "Unknown source field(s): "
                    + ", ".join(unknown_source_fields)
                    + "."
                )

            identity = target_entity.get("identity", {})
            target_identity_fields = identity.get("fields", [])

            if not isinstance(target_identity_fields, list):
                target_identity_fields = []

            if not target_identity_fields:
                raise ValueError(
                    f"Target entity '{request.target_entity}' "
                    "must define an identity before it can be referenced "
                    "by a foreign key."
                )

            if len(request.source_fields) != len(target_identity_fields):
                raise ValueError(
                    "The number of source fields must match the number "
                    "of target identity fields."
                )

            foreign_key = {
                "name": _build_foreign_key_name(
                    request.source_entity,
                    request.source_fields,
                    request.target_entity,
                ),
                "source": {
                    "entity": request.source_entity,
                    "fields": list(request.source_fields),
                },
                "target": {
                    "entity": request.target_entity,
                    "fields": list(target_identity_fields),
                },
            }

            foreign_keys = specification.setdefault(
                "foreign_keys",
                [],
            )

            if foreign_key in foreign_keys:
                raise ValueError(
                    "Foreign key already exists."
                )

            candidate = deepcopy(specification)
            candidate.setdefault("foreign_keys", []).append(
                foreign_key,
            )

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
                    activity_type=ActivityType.FOREIGN_KEY_ADDED,
                    title="Foreign key added",
                    description=(
                        f"Added foreign key "
                        f"'{foreign_key['name']}'"
                    ),
                    data_model_id=data_model_id,
                    metadata=foreign_key,
                )

            return foreign_key

    def delete_foreign_key(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: ExistingForeignKeyRequest,
    ) -> dict[str, Any] | None:
        """Delete an existing deterministic foreign key."""
        with self._specification_repository.transaction(data_model_id):

            specification = self.get_specification(
                data_model_id=data_model_id,
            )

            if specification is None:
                return None

            foreign_keys = specification.get("foreign_keys", [])

            existing = next(
                (
                    foreign_key
                    for foreign_key in foreign_keys
                    if isinstance(foreign_key, dict)
                    and foreign_key.get("name") == request.name
                ),
                None,
            )

            if existing is None:
                raise ValueError("Foreign key not found.")

            for relationship in specification.get("relationships", []):
                if not isinstance(relationship, dict):
                    continue

                if _relationship_uses_foreign_key(relationship, existing):
                    raise ValueError(
                        f"Cannot delete foreign key '{request.name}' because "
                        "it is used by relationship "
                        f"'{relationship.get('source')}' → "
                        f"'{relationship.get('target')}'. Delete that relationship first."
                    )

            candidate = deepcopy(specification)

            candidate["foreign_keys"] = [
                foreign_key
                for foreign_key in foreign_keys
                if foreign_key != existing
            ]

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
                    activity_type=ActivityType.FOREIGN_KEY_DELETED,
                    title="Foreign key deleted",
                    description=(
                        f"Deleted foreign key '{existing['name']}'"
                    ),
                    data_model_id=data_model_id,
                    metadata=existing,
                )

            return existing
