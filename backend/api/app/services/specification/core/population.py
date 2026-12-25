"""
Specification Population Operations

Author:
-------
Ranjoy Sen

Purpose:
--------
Implement population target and scaling updates for specification entities.

Responsibilities:
-----------------
- Update entity population targets in the canonical specification.
- Update entity population scaling settings.
- Persist population changes and record the corresponding activity.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.constants.activity import ActivityType
from app.models.population_scaling_model import (
    POPULATION_SCALING_VALUES,
    PopulationScaling,
)

from app.services.specification.core.context import SpecificationDomainService


class PopulationService(SpecificationDomainService):
    """Implement focused specification domain operations."""

    def update_entity_population(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        count: int,
    ) -> dict[str, Any] | None:
        """Update entity population using the standard change-log convention."""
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

            existing_population = entity.get("population", {})
            previous_count = existing_population.get("count")

            if previous_count == count:
                return updated_entity

            updated_entity["population"] = {
                "count": count,
                "scaling": existing_population.get(
                    "scaling", PopulationScaling.SCALABLE.value
                ),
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
                    title="Updated Entity population",
                    description=(
                        f"Updated population for entity '{entity_name}' "
                        f"from {previous_count} to {count}"
                    ),
                    data_model_id=data_model_id,
                    metadata={
                        "entity_name": entity_name,
                        "changes": [
                            {
                                "field": "population",
                                "from": previous_count,
                                "to": count,
                            }
                        ],
                    },
                )

            return updated_entity

    def update_entity_population_scaling(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        scaling: str,
    ) -> dict[str, Any] | None:
        """Update the population scaling intent of an entity."""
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

            if scaling not in POPULATION_SCALING_VALUES:
                raise ValueError(
                    f"Invalid population scaling: {scaling}"
                )

            existing_population = entity.get("population") or {}
            existing_scaling = existing_population.get(
                "scaling",
                PopulationScaling.SCALABLE.value,
            )

            if existing_scaling == scaling:
                return entity

            candidate = deepcopy(specification)

            updated_entity = next(
                item
                for item in candidate["entities"]
                if item.get("name") == entity_name
            )

            population = updated_entity.setdefault(
                "population",
                {},
            )

            population["scaling"] = scaling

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
                    title="Entity updated",
                    description=(
                        f"Updated population scaling for entity "
                        f"'{entity_name}'"
                    ),
                    data_model_id=data_model_id,
                    metadata={
                        "entity_name": entity_name,
                        "operation": "UPDATE_POPULATION_SCALING",
                        "scaling": scaling,
                    },
                )

            return updated_entity
