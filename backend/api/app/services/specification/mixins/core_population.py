"""
Specification Population Facade Mixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose stable facade methods for specification population operations.

Responsibilities:
-----------------
- Delegate population plan acceptance to the population plan service.
- Delegate population target updates to the population domain service.
- Delegate population scaling updates while preserving public signatures.
"""
from __future__ import annotations

from typing import Any

class PopulationFacadeMixin:
    """Expose stable public operations for one specification domain."""

    def accept_population_plan(
        self,
        data_model_id: str,
        actor_user_id: str,
        populations: dict[str, int],
    ) -> dict[str, Any] | None:
        """Persist an accepted population plan into the canonical specification."""
        return self._population_plan.accept_population_plan(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            populations=populations,
        )

    def update_entity_population(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        count: int,
    ) -> dict[str, Any] | None:
        """Update entity population using the standard change-log convention."""
        return self._population.update_entity_population(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            entity_name=entity_name,
            count=count,
        )

    def update_entity_population_scaling(
        self,
        data_model_id: str,
        actor_user_id: str,
        entity_name: str,
        scaling: str,
    ) -> dict[str, Any] | None:
        """Update the population scaling intent of an entity."""
        return self._population.update_entity_population_scaling(
            data_model_id=data_model_id,
            actor_user_id=actor_user_id,
            entity_name=entity_name,
            scaling=scaling,
        )
