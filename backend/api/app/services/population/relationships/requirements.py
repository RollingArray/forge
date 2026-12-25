"""
File: requirements.py
Purpose: Derive population requirements from FORGE relationships.

The rules in this module preserve the population-planning semantics
established by Experiment 023.

Author:
-------
Ranjoy Sen

Purpose:
--------
Derive population requirements from declared FORGE relationships.

Responsibilities:
-----------------
- Parse relationship endpoints and resolve entity populations.
- Analyze one-to-one relationship requirements.
- Analyze one-to-many and many-to-one requirements.
- Aggregate relationship population requirements by entity.
- Preserve established Experiment 023 planning semantics.
"""

from typing import Any

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RELATIONSHIP_TYPE_MANY_TO_MANY,
    RELATIONSHIP_TYPE_MANY_TO_ONE,
    RELATIONSHIP_TYPE_ONE_TO_MANY,
    RELATIONSHIP_TYPE_ONE_TO_ONE,
)

from app.interfaces.entity_population import EntityPopulation
from app.interfaces.population_requirement import PopulationRequirement
from app.services.shared.relationships.endpoint import parse_relationship_endpoint


def _split_endpoint(endpoint: Any, role: str) -> tuple[str, tuple[str, ...]]:
    """Read an entity and its ordered fields from a canonical endpoint."""

    parsed = parse_relationship_endpoint(endpoint, role)
    return parsed.entity, parsed.fields


def _get_population(
    populations: dict[str, Any],
    entity: str,
) -> int | None:
    """Return the requested population for an entity."""

    population = populations.get(entity)

    if population is None:
        return None

    if isinstance(population, EntityPopulation):
        return population.requested

    if isinstance(population, dict):
        return population.get(
            "requested",
            population.get("count"),
        )

    if isinstance(population, int):
        return population

    return None


def _analyze_one_to_one(
    source_entity: str,
    target_entity: str,
    source_participation: str,
    target_participation: str,
    source_population: int | None,
    target_population: int | None,
    relationship_name: str,
) -> list[PopulationRequirement]:
    """Derive requirements for ONE_TO_ONE."""

    requirements: list[PopulationRequirement] = []

    if source_participation == RELATIONSHIP_PARTICIPATION_MANDATORY and source_population is not None:
        requirements.append(
            PopulationRequirement(
                entity=target_entity,
                minimum=source_population,
                relationship=relationship_name,
                reason=(
                    f"ONE_TO_ONE relationship requires at least "
                    f"{source_population} {target_entity} records "
                    f"to support the mandatory participation of "
                    f"{source_entity}."
                ),
            )
        )

    if target_participation == RELATIONSHIP_PARTICIPATION_MANDATORY and target_population is not None:
        requirements.append(
            PopulationRequirement(
                entity=source_entity,
                minimum=target_population,
                relationship=relationship_name,
                reason=(
                    f"ONE_TO_ONE relationship requires at least "
                    f"{target_population} {source_entity} records "
                    f"to support the mandatory participation of "
                    f"{target_entity}."
                ),
            )
        )

    return requirements


def _analyze_one_to_many(
    source_entity: str,
    target_entity: str,
    source_participation: str,
    target_participation: str,
    source_population: int | None,
    target_population: int | None,
    relationship_name: str,
) -> list[PopulationRequirement]:
    """Derive requirements for ONE_TO_MANY."""

    requirements: list[PopulationRequirement] = []

    if (
        target_participation == RELATIONSHIP_PARTICIPATION_MANDATORY
        and target_population is not None
        and target_population > 0
    ):
        requirements.append(
            PopulationRequirement(
                entity=source_entity,
                minimum=1,
                relationship=relationship_name,
                reason=(
                    f"ONE_TO_MANY relationship requires at least "
                    f"one {source_entity} record because "
                    f"{target_entity} participation is mandatory."
                ),
            )
        )

    if source_participation == RELATIONSHIP_PARTICIPATION_MANDATORY and source_population is not None:
        requirements.append(
            PopulationRequirement(
                entity=target_entity,
                minimum=source_population,
                relationship=relationship_name,
                reason=(
                    f"ONE_TO_MANY relationship requires at least "
                    f"{source_population} {target_entity} records "
                    f"because every {source_entity} must participate."
                ),
            )
        )

    return requirements


def _analyze_many_to_one(
    source_entity: str,
    target_entity: str,
    source_participation: str,
    target_participation: str,
    source_population: int | None,
    target_population: int | None,
    relationship_name: str,
) -> list[PopulationRequirement]:
    """Derive requirements for MANY_TO_ONE."""

    requirements: list[PopulationRequirement] = []

    if (
        source_participation == RELATIONSHIP_PARTICIPATION_MANDATORY
        and source_population is not None
        and source_population > 0
    ):
        requirements.append(
            PopulationRequirement(
                entity=target_entity,
                minimum=1,
                relationship=relationship_name,
                reason=(
                    f"MANY_TO_ONE relationship requires at least "
                    f"one {target_entity} record because "
                    f"{source_entity} participation is mandatory."
                ),
            )
        )

    if target_participation == RELATIONSHIP_PARTICIPATION_MANDATORY and target_population is not None:
        requirements.append(
            PopulationRequirement(
                entity=source_entity,
                minimum=target_population,
                relationship=relationship_name,
                reason=(
                    f"MANY_TO_ONE relationship requires at least "
                    f"{target_population} {source_entity} records "
                    f"because every {target_entity} must participate."
                ),
            )
        )

    return requirements


def analyze_relationship(
    relationship: dict[str, Any],
    populations: dict[str, Any],
) -> list[PopulationRequirement]:
    """Analyze one relationship for minimum population requirements."""

    source_entity, _ = _split_endpoint(
        relationship["source"],
        "source",
    )
    target_entity, _ = _split_endpoint(
        relationship["target"],
        "target",
    )

    relationship_type = relationship["type"]

    source_participation = relationship.get(
        "source_participation",
        RELATIONSHIP_PARTICIPATION_MANDATORY,
    )

    target_participation = relationship.get(
        "target_participation",
        RELATIONSHIP_PARTICIPATION_MANDATORY,
    )

    source_population = _get_population(
        populations,
        source_entity,
    )

    target_population = _get_population(
        populations,
        target_entity,
    )

    relationship_name = f"{relationship['source']} -> {relationship['target']}"

    if relationship_type == RELATIONSHIP_TYPE_ONE_TO_ONE:
        return _analyze_one_to_one(
            source_entity=source_entity,
            target_entity=target_entity,
            source_participation=source_participation,
            target_participation=target_participation,
            source_population=source_population,
            target_population=target_population,
            relationship_name=relationship_name,
        )

    if relationship_type == RELATIONSHIP_TYPE_ONE_TO_MANY:
        return _analyze_one_to_many(
            source_entity=source_entity,
            target_entity=target_entity,
            source_participation=source_participation,
            target_participation=target_participation,
            source_population=source_population,
            target_population=target_population,
            relationship_name=relationship_name,
        )

    if relationship_type == RELATIONSHIP_TYPE_MANY_TO_ONE:
        return _analyze_many_to_one(
            source_entity=source_entity,
            target_entity=target_entity,
            source_participation=source_participation,
            target_participation=target_participation,
            source_population=source_population,
            target_population=target_population,
            relationship_name=relationship_name,
        )

    if relationship_type == RELATIONSHIP_TYPE_MANY_TO_MANY:
        return []

    raise ValueError(f"Unsupported relationship type: {relationship_type!r}")


def analyze_populations(
    relationships: list[dict[str, Any]],
    populations: dict[str, Any],
) -> list[PopulationRequirement]:
    """Analyze all relationships."""

    requirements: list[PopulationRequirement] = []

    for relationship in relationships:
        requirements.extend(
            analyze_relationship(
                relationship=relationship,
                populations=populations,
            )
        )

    return requirements


def minimum_requirements_by_entity(
    requirements: list[PopulationRequirement],
) -> dict[str, int]:
    """Collapse requirements to the strongest minimum per entity."""

    minimums: dict[str, int] = {}

    for requirement in requirements:
        current = minimums.get(
            requirement.entity,
            0,
        )

        minimums[requirement.entity] = max(
            current,
            requirement.minimum,
        )

    return minimums
