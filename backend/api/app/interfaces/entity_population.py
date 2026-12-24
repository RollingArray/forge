"""
File: entity_population.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Represent the population configuration for an entity.
- Support explicit and automatic population definitions.
- Validate population configuration at construction time.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.population_mode_model import PopulationMode
from app.models.population_status_model import PopulationStatus


@dataclass
class EntityPopulation:
    """Population request and resolution state for one entity."""

    entity: str
    mode: PopulationMode
    requested: int | None = None
    minimum_feasible: int | None = None
    resolved: int | None = None
    status: PopulationStatus = PopulationStatus.UNRESOLVED
    reason: str | None = None
    recommendation: str | None = None

    def __post_init__(self) -> None:
        if self.mode == PopulationMode.EXPLICIT:
            if self.requested is None:
                raise ValueError(
                    f"Explicit population for '{self.entity}' "
                    "requires a requested count."
                )

            if self.requested < 0:
                raise ValueError(f"Population for '{self.entity}' cannot be negative.")

        if self.mode == PopulationMode.AUTO and self.requested is not None:
            raise ValueError(
                f"AUTO population for '{self.entity}' "
                "cannot have a requested count."
            )

    @classmethod
    def explicit(
        cls,
        entity: str,
        count: int,
    ) -> EntityPopulation:
        return cls(
            entity=entity,
            mode=PopulationMode.EXPLICIT,
            requested=count,
            resolved=count,
        )

    @classmethod
    def auto(
        cls,
        entity: str,
    ) -> EntityPopulation:
        return cls(
            entity=entity,
            mode=PopulationMode.AUTO,
        )
