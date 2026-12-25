"""
Specification Entity Operations

Author:
-------
Ranjoy Sen

Purpose:
--------
Implement entity creation and update operations for a specification.

Responsibilities:
-----------------
- Create entities in the canonical specification.
- Update entity attributes while preserving existing validation rules.
- Persist entity changes and record the corresponding activity.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.models.population_scaling_model import PopulationScaling

from app.models.specification_entity_model import (
    CreateEntityRequest,
    UpdateEntityRequest,
)
from app.constants.activity import ActivityType

from app.services.specification.core.context import SpecificationDomainService


class EntityService(SpecificationDomainService):
    """Implement focused specification domain operations."""

    def create_entity(
        self,
        data_model_id: str,
        actor_user_id: str,
        request: CreateEntityRequest,
    ) -> dict[str, Any] | None:
        """Create and persist an entity in the canonical specification."""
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

            if any(
                entity.get("name") == request.name
                for entity in entities
            ):
                raise ValueError(
                    f"Entity already exists: {request.name}"
                )

            entity: dict[str, Any] = {
                "name": request.name,
                "description": request.description,
                "fields": [],
            }

            if request.population is not None:
                entity["population"] = {
                    "count": (
                        request.population.count
                        if request.population.count is not None
                        else 100
                    ),
                    "scaling": request.population.scaling.value,
                }
            else:
                entity["population"] = {
                    "count": 100,
                    "scaling": PopulationScaling.SCALABLE.value,
                }

            candidate = deepcopy(specification)
            candidate["entities"].append(entity)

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
                    activity_type=ActivityType.ENTITY_ADDED,
                    title="Entity added",
                    description=f"Added entity '{request.name}'",
                    data_model_id=data_model_id,
                    metadata={
                        "entity_name": request.name,
                        "population": entity["population"].get("count"),
                        "scaling": entity["population"]["scaling"],
                    },
                )

            return entity

    def update_entity(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        request: UpdateEntityRequest,
    ) -> dict[str, Any] | None:
        """Update entity details and population as one logical operation."""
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

            candidate = deepcopy(specification)
            updated_entity = next(
                item
                for item in candidate["entities"]
                if item.get("name") == entity_name
            )

            changes: list[dict[str, object]] = []

            previous_description = entity.get("description", "")
            if previous_description != request.description:
                changes.append(
                    {
                        "field": "description",
                        "from": previous_description,
                        "to": request.description,
                    }
                )
                updated_entity["description"] = request.description

            existing_population = entity.get("population") or {}
            if request.population is not None:
                previous_population = existing_population.get("count")
                if previous_population != request.population:
                    changes.append(
                        {
                            "field": "population",
                            "from": previous_population,
                            "to": request.population,
                        }
                    )
                    updated_entity["population"] = {
                        "count": request.population,
                        "scaling": existing_population.get(
                            "scaling",
                            PopulationScaling.SCALABLE.value,
                        ),
                    }

            if request.scaling is not None:
                previous_scaling = existing_population.get(
                    "scaling",
                    PopulationScaling.SCALABLE.value,
                )
                requested_scaling = request.scaling.value

                if previous_scaling != requested_scaling:
                    changes.append(
                        {
                            "field": "population_scaling",
                            "from": previous_scaling,
                            "to": requested_scaling,
                        }
                    )
                    updated_population = updated_entity.setdefault(
                        "population",
                        {},
                    )
                    updated_population["scaling"] = requested_scaling

            if not changes:
                return updated_entity

            self._specification_repository.save(
                data_model_id=data_model_id,
                specification=candidate,
            )

            data_model = self._data_model_repository.get_by_id_any(
                data_model_id=data_model_id,
            )

            if data_model is not None:
                changed_fields = [str(change["field"]) for change in changes]

                if changed_fields == ["description"]:
                    title = "Updated Entity description"
                    description = (
                        f"Updated the description of entity '{entity_name}'"
                    )
                elif changed_fields == ["population"]:
                    title = "Updated Entity population"
                    change = changes[0]
                    description = (
                        f"Updated population for entity '{entity_name}' "
                        f"from {change['from']} to {change['to']}"
                    )
                elif changed_fields == ["population_scaling"]:
                    title = "Updated Entity population scaling"
                    change = changes[0]
                    description = (
                        f"Updated population scaling for entity "
                        f"'{entity_name}' from {change['from']} "
                        f"to {change['to']}"
                    )
                else:
                    title = "Updated Entity"
                    description = (
                        f"Updated configuration for entity '{entity_name}'"
                    )

                self._activity_service.record(
                    owner_user_id=data_model.owner_user_id,
                    actor_user_id=actor_user_id,
                    activity_type=ActivityType.ENTITY_UPDATED,
                    title=title,
                    description=description,
                    data_model_id=data_model_id,
                    metadata={
                        "entity_name": entity_name,
                        "changes": changes,
                    },
                )

            return updated_entity
