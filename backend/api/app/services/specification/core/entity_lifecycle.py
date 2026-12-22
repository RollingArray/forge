"""
Specification Entity Lifecycle Operations

Author:
-------
Ranjoy Sen

Purpose:
--------
Implement entity identity changes and entity deletion for a specification.

Responsibilities:
-----------------
- Update entity identity while preserving dependent references.
- Prevent entity deletion when relationships or dependencies still reference it.
- Persist permitted lifecycle changes and record the corresponding activity.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.constants.activity import ActivityType

from app.services.specification.core.context import SpecificationDomainService


class EntityLifecycleService(SpecificationDomainService):
    """Implement focused specification domain operations."""

    def update_entity_identity(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        fields: list[str],
    ) -> dict[str, Any] | None:
        """Define the identity fields for an existing entity."""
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
                raise ValueError(
                    f"Unknown entity: {entity_name}"
                )

            entity_fields = {
                field.get("name")
                for field in entity.get("fields", [])
            }

            unknown_fields = [
                field
                for field in fields
                if field not in entity_fields
            ]

            if unknown_fields:
                raise ValueError(
                    "Unknown identity field(s): "
                    + ", ".join(unknown_fields)
                )

            current_identity = entity.get("identity") or {}
            previous_fields = list(current_identity.get("fields") or [])
            updated_fields = list(fields)

            if previous_fields == updated_fields:
                return entity

            candidate = deepcopy(specification)

            candidate_entity = next(
                item
                for item in candidate["entities"]
                if item.get("name") == entity_name
            )

            candidate_entity["identity"] = {
                "fields": updated_fields,
            }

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
                    activity_type=ActivityType.ENTITY_UPDATED,
                    title="Entity identity updated",
                    description=(
                        f"Updated identity for entity "
                        f"'{entity_name}'"
                    ),
                    data_model_id=data_model_id,
                    metadata={
                        "entity_name": entity_name,
                        "identity_fields": updated_fields,
                        "composite": len(updated_fields) > 1,
                        "changes": [
                            {
                                "field": "identity.fields",
                                "from": previous_fields,
                                "to": updated_fields,
                            }
                        ],
                    },
                )

            return candidate_entity

    def delete_entity(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
    ) -> bool:
        """Delete an entity when no specification references depend on it."""
        with self._specification_repository.transaction(data_model_id):

            specification = self.get_specification(
                data_model_id=data_model_id,
            )

            if specification is None:
                return False

            entities = specification.setdefault("entities", [])

            entity = next(
                (
                    item
                    for item in entities
                    if item.get("name") == entity_name
                ),
                None,
            )

            if entity is None:
                return False

            relationships = specification.get(
                "relationships",
                [],
            )

            for relationship in relationships:
                for key in ("source", "target"):
                    reference = relationship.get(key)

                    if (
                        isinstance(reference, str)
                        and reference.split(".", 1)[0] == entity_name
                    ):
                        raise ValueError(
                            f"Entity '{entity_name}' is referenced by "
                            "a relationship."
                        )

            foreign_keys = specification.get(
                "foreign_keys",
                [],
            )

            for foreign_key in foreign_keys:
                for key in ("source", "target"):
                    endpoint = foreign_key.get(key, {})

                    if (
                        isinstance(endpoint, dict)
                        and endpoint.get("entity") == entity_name
                    ):
                        raise ValueError(
                            f"Entity '{entity_name}' is referenced by "
                            "a foreign key."
                        )

            dependencies = specification.get(
                "dependencies",
                [],
            )

            for dependency in dependencies:
                references = [
                    dependency.get("target"),
                    *dependency.get("source_fields", []),
                ]

                if any(
                    isinstance(reference, str)
                    and reference.split(".", 1)[0] == entity_name
                    for reference in references
                ):
                    raise ValueError(
                        f"Entity '{entity_name}' is referenced by "
                        "a dependency."
                    )

            candidate = deepcopy(specification)

            candidate["entities"] = [
                item
                for item in candidate["entities"]
                if item.get("name") != entity_name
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
                    activity_type=ActivityType.ENTITY_DELETED,
                    title="Entity deleted",
                    description=f"Deleted entity '{entity_name}'",
                    data_model_id=data_model_id,
                    metadata={
                        "entity_name": entity_name,
                    },
                )

            return True
