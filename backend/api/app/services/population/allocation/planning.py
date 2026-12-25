"""File: planning.py

Population Allocation Planning

Author:
-------
Ranjoy Sen

Purpose:
--------
Prepare and execute independent population-planning passes for allocation.

Responsibilities:
-----------------
- Build planner inputs from FIXED and SCALABLE population definitions.
- Resolve entity metadata and relationship dependencies.
- Execute baseline-one minimum derivation passes.
- Execute AUTO maximum derivation passes.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from app.models.population_scaling_model import PopulationScaling

from app.models.population_mode_model import PopulationMode

from ..adapter import (
    build_dependencies_by_entity,
    build_entities_metadata,
)
from ..planning.planner import PopulationPlan, build_population_plan


class ScalablePlannerMode(str, Enum):
    """Internal modes for scalable-population planning passes."""

    BASELINE_ONE = "BASELINE_ONE"
    AUTO = "AUTO"


def _planner_inputs(
    specification: dict[str, Any],
    counts: dict[str, int],
    scaling: dict[str, str],
    scalable_mode: ScalablePlannerMode,
) -> dict[str, Any]:
    """
    Build inputs for one independent population-planning pass.

    scalable_mode:
        BASELINE_ONE: use 1 for every SCALABLE entity.
        AUTO: use AUTO for every SCALABLE entity.

    FIXED populations always retain their declared counts.
    """

    if not isinstance(scalable_mode, ScalablePlannerMode):
        raise ValueError(f"Unsupported scalable planner mode: {scalable_mode}")

    populations: dict[str, int | str] = {}

    for name in counts:
        if scaling[name] == PopulationScaling.FIXED.value:
            populations[name] = counts[name]
        elif scalable_mode is ScalablePlannerMode.BASELINE_ONE:
            populations[name] = 1
        else:
            populations[name] = PopulationMode.AUTO.value

    return {
        "populations": populations,
        "relationships": list(specification.get("relationships", [])),
        "entities": build_entities_metadata(specification),
        "dependencies": build_dependencies_by_entity(specification),
    }

def _build_planner_pass(
    specification: dict[str, Any],
    counts: dict[str, int],
    scaling: dict[str, str],
    scalable_mode: ScalablePlannerMode,
) -> PopulationPlan:
    """Build one population-planning pass using the requested baseline."""

    inputs = _planner_inputs(
        specification=specification,
        counts=counts,
        scaling=scaling,
        scalable_mode=scalable_mode,
    )

    return build_population_plan(
        populations=inputs["populations"],
        relationships=inputs["relationships"],
        dependencies_by_entity=inputs["dependencies"],
        entities=inputs["entities"],
        specification=specification,
        derive_capacity_limits=(scalable_mode is ScalablePlannerMode.AUTO),
    )


def _derive_minimum_bounds(
    *,
    specification: dict[str, Any],
    counts: dict[str, int],
    scaling: dict[str, str],
    scalable: list[str],
) -> tuple[PopulationPlan, dict[str, int]]:
    """Derive minimum populations using the baseline-one planning pass."""
    plan = _build_planner_pass(
        specification=specification,
        counts=counts,
        scaling=scaling,
        scalable_mode=ScalablePlannerMode.BASELINE_ONE,
    )
    minimums = {
        name: max(1, plan.minimums.get(name, 0))
        for name in scalable
    }
    return plan, minimums


def _derive_maximum_bounds(
    *,
    specification: dict[str, Any],
    counts: dict[str, int],
    scaling: dict[str, str],
    scalable: list[str],
) -> tuple[PopulationPlan, dict[str, int | None]]:
    """Derive maximum populations using the AUTO planning pass."""
    plan = _build_planner_pass(
        specification=specification,
        counts=counts,
        scaling=scaling,
        scalable_mode=ScalablePlannerMode.AUTO,
    )
    maximums = {
        name: plan.maximums[name]
        for name in scalable
        if name in plan.maximums
    }
    return plan, maximums
