"""
Specification Relationship Operations

Author:
-------
Ranjoy Sen

Purpose:
--------
Implement relationship creation and deletion using specification foreign keys.

Responsibilities:
-----------------
- Create relationships from compatible foreign-key mappings.
- Resolve relationship endpoints from the selected foreign-key mapping.
- Delete relationships while preserving canonical specification consistency.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.models.specification_relationship_model import (
    CreateRelationshipRequest,
)
from app.constants.activity import ActivityType
from app.services.specification.core.helpers.relationship_helpers import _relationship_endpoints_for_foreign_key

from app.services.specification.core.context import SpecificationDomainService


class RelationshipService(SpecificationDomainService):
    """Implement focused specification domain operations."""

    def create_relationship(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: CreateRelationshipRequest,
    ) -> dict[str, Any] | None:
        """Create a relationship using an existing compatible foreign key."""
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
                    "A relationship must connect two different entities."
                )

            foreign_keys = specification.get("foreign_keys", [])

            compatible_foreign_keys = [
                foreign_key
                for foreign_key in foreign_keys
                if (
                    foreign_key.get("source", {}).get("entity")
                    == request.source_entity
                    and foreign_key.get("target", {}).get("entity")
                    == request.target_entity
                )
                or (
                    foreign_key.get("source", {}).get("entity")
                    == request.target_entity
                    and foreign_key.get("target", {}).get("entity")
                    == request.source_entity
                )
            ]

            if not compatible_foreign_keys:
                raise ValueError(
                    f"No compatible foreign key exists between "
                    f"'{request.source_entity}' and "
                    f"'{request.target_entity}'. "
                    "Define a foreign key first."
                )

            if len(compatible_foreign_keys) > 1:
                names = [
                    foreign_key.get("name", "Unnamed foreign key")
                    for foreign_key in compatible_foreign_keys
                ]

                raise ValueError(
                    "Multiple foreign keys exist between "
                    f"'{request.source_entity}' and "
                    f"'{request.target_entity}': "
                    + ", ".join(names)
                    + "."
                )

            foreign_key = compatible_foreign_keys[0]

            relationship_source, relationship_target = (
                _relationship_endpoints_for_foreign_key(
                    foreign_key,
                    request.source_entity,
                )
            )

            relationship = {
                "source": relationship_source,
                "target": relationship_target,
                "type": request.type,
                "source_participation": request.source_participation,
                "target_participation": request.target_participation,
            }

            relationships = specification.setdefault(
                "relationships",
                [],
            )

            if relationship in relationships:
                raise ValueError(
                    "Relationship already exists."
                )

            candidate = deepcopy(specification)
            candidate["relationships"].append(relationship)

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
                    activity_type=ActivityType.RELATIONSHIP_ADDED,
                    title="Relationship added",
                    description=(
                        f"Added relationship "
                        f"'{relationship['source']}' → "
                        f"'{relationship['target']}'"
                    ),
                    data_model_id=data_model_id,
                    metadata={
                        **relationship,
                        "foreign_key": foreign_key.get("name"),
                    },
                )

            return relationship

    def delete_relationship(
        self,
        data_model_id: str,
        actor_user_id: str,
        relationship: dict[str, Any],
    ) -> bool:
        """Delete an existing relationship."""
        with self._specification_repository.transaction(data_model_id):

            specification = self.get_specification(
                data_model_id=data_model_id,
            )

            if specification is None:
                return False

            relationships = specification.get(
                "relationships",
                [],
            )

            if relationship not in relationships:
                return False

            candidate = deepcopy(specification)

            candidate["relationships"] = [
                item
                for item in candidate["relationships"]
                if item != relationship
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
                    activity_type=ActivityType.RELATIONSHIP_DELETED,
                    title="Relationship deleted",
                    description=(
                        f"Deleted relationship "
                        f"'{relationship.get('source')}' → "
                        f"'{relationship.get('target')}'"
                    ),
                    data_model_id=data_model_id,
                    metadata=relationship,
                )

            return True
