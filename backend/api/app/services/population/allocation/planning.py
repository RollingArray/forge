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

from typing import Any

from ..adapter import (
    build_dependencies_by_entity,
    build_entities_metadata,
)
from ..planning.planner import PopulationPlan, build_population_plan

def _planner_inputs(
    specification: dict[str, Any],
    counts: dict[str, int],
    scaling: dict[str, str],
    scalable_mode: str,
) -> dict[str, Any]:
    """
    Build inputs for one independent population-planning pass.

    scalable_mode:
        BASELINE_ONE: use 1 for every SCALABLE entity.
        AUTO: use AUTO for every SCALABLE entity.

    FIXED populations always retain their declared counts.
    """

    if scalable_mode not in {"BASELINE_ONE", "AUTO"}:
        raise ValueError(f"Unsupported scalable planner mode: {scalable_mode}")

    populations: dict[str, int | str] = {}

    for name in counts:
        if scaling[name] == "FIXED":
            populations[name] = counts[name]
        elif scalable_mode == "BASELINE_ONE":
            populations[name] = 1
        else:
            populations[name] = "AUTO"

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
    scalable_mode: str,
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
        derive_capacity_limits=(scalable_mode == "AUTO"),
    )
