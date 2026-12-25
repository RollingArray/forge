"""
Specification Population Plan Acceptance

Author:
-------
Ranjoy Sen

Purpose:
--------
Apply an accepted population plan to the canonical specification.

Responsibilities:
-----------------
- Accept population values produced by the population planning workflow.
- Apply accepted values to their corresponding specification entities.
- Persist the accepted plan using the existing transaction and activity behavior.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.models.population_scaling_model import PopulationScaling

from app.constants.activity import ActivityType

from app.services.specification.core.context import SpecificationDomainService


class PopulationPlanService(SpecificationDomainService):
    """Implement focused specification domain operations."""

    def accept_population_plan(
        self,
        data_model_id: str,
        actor_user_id: str,
        populations: dict[str, int],
    ) -> dict[str, Any] | None:
        """Persist an accepted population plan into the canonical specification."""
        with self._specification_repository.transaction(data_model_id):

            specification = self.get_specification(
                data_model_id=data_model_id,
            )

            if specification is None:
                return None

            specification_entities = specification.get("entities", [])
            specification_by_name = {
                entity.get("name"): entity
                for entity in specification_entities
            }

            unknown_entities = [
                entity_name
                for entity_name in populations
                if entity_name not in specification_by_name
            ]

            if unknown_entities:
                raise ValueError(
                    "Unknown population entity(s): "
                    + ", ".join(sorted(unknown_entities))
                )

            invalid_populations = [
                entity_name
                for entity_name, count in populations.items()
                if isinstance(count, bool)
                or not isinstance(count, int)
                or count < 0
            ]

            if invalid_populations:
                raise ValueError(
                    "Population counts must be non-negative integers: "
                    + ", ".join(sorted(invalid_populations))
                )

            fixed_population_changes = []

            for entity_name, requested_count in populations.items():
                entity = specification_by_name[entity_name]
                existing_population = entity.get("population") or {}

                if (
                    existing_population.get(
                        "scaling", PopulationScaling.SCALABLE.value
                    )
                    != PopulationScaling.FIXED.value
                ):
                    continue

                existing_count = existing_population.get("count")

                if requested_count != existing_count:
                    fixed_population_changes.append(
                        (
                            entity_name,
                            existing_count,
                            requested_count,
                        )
                    )

            if fixed_population_changes:
                details = "; ".join(
                    (
                        f"{entity_name}: fixed count is "
                        f"{existing_count!r}, requested count is "
                        f"{requested_count!r}"
                    )
                    for entity_name, existing_count, requested_count
                    in fixed_population_changes
                )

                raise ValueError(
                    "FIXED entity populations cannot be changed: "
                    + details
                )

            candidate = deepcopy(specification)

            for entity in candidate.get("entities", []):
                entity_name = entity.get("name")

                if entity_name not in populations:
                    continue

                existing_population = entity.get("population") or {}

                entity["population"] = {
                    "count": populations[entity_name],
                    "scaling": existing_population.get(
                        "scaling",
                        PopulationScaling.SCALABLE.value,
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
                    activity_type=ActivityType.POPULATION_PLAN_ACCEPTED,
                    title="Population plan accepted",
                    description="Accepted population plan for generation",
                    data_model_id=data_model_id,
                    metadata={
                        "operation": "ACCEPT_POPULATION_PLAN",
                        "outcome": "ACCEPTED",
                        "entity_count": len(populations),
                        "total_population": sum(populations.values()),
                    },
                )

            return candidate
