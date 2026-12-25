"""File: allocation_validation.py

Population Allocation Input Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate target values and population definitions before allocation.

Responsibilities:
-----------------
- Validate positive integer allocation targets.
- Validate entity names and population definitions.
- Preserve FIXED and SCALABLE population semantics.
- Reject invalid counts and scaling modes.
"""

from __future__ import annotations

from typing import Any

from app.models.population_scaling_model import (
    POPULATION_SCALING_VALUES,
    PopulationScaling,
)


def _validate_positive_integer(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field_name} must be an integer.")
    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")
    return value

def _validate_population_inputs(
    specification: dict[str, Any],
) -> tuple[dict[str, int], dict[str, str]]:
    """Validate populations while preserving FIXED and SCALABLE semantics."""

    entities = specification.get("entities")
    if not isinstance(entities, list) or not entities:
        raise ValueError("Specification must contain at least one entity.")

    counts: dict[str, int] = {}
    scaling: dict[str, str] = {}

    for entity in entities:
        if (
            not isinstance(entity, dict)
            or not isinstance(entity.get("name"), str)
            or not entity["name"].strip()
        ):
            raise ValueError("Every entity must have a valid name.")

        name = entity["name"]

        if name in counts:
            raise ValueError(f"Duplicate entity name: {name}")

        population = entity.get("population") or {}
        if not isinstance(population, dict):
            raise ValueError(f"Population definition for '{name}' must be an object.")

        mode = population.get("scaling", PopulationScaling.SCALABLE.value)
        if mode not in POPULATION_SCALING_VALUES:
            raise ValueError(
                f"Population scaling for '{name}' must be FIXED or SCALABLE."
            )

        count = population.get("count")

        if count is None:
            if mode == PopulationScaling.FIXED.value:
                raise ValueError(
                    f"FIXED entity '{name}' must have an explicit population count."
                )

            # SCALABLE entities may use AUTO. Their previous count is not
            # an allocation minimum or weight.
            counts[name] = 0
        else:
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise ValueError(
                    f"Population count for '{name}' must be a " "non-negative integer."
                )

            counts[name] = count

        scaling[name] = mode

    return counts, scaling
