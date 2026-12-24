"""File: allocator.py.py

Constraint-Aware Population Allocation

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinate exact-target population allocation across SCALABLE entities.

Responsibilities:
-----------------
- Validate allocation requests and specification readiness.
- Derive independent minimum and maximum population bounds.
- Coordinate integer allocation and independent verification.
- Preserve FIXED populations and allocation diagnostics.
"""

from typing import Any

from app.models.population_allocation_status_model import (
    PopulationAllocationStatus,
)

from ..constraints.analysis import analyze_specification_constraints
from .bounds import (
    contradictory_population_bounds,
    fixed_population_bound_violations,
)
from .execution import execute_population_allocation
from .models import (
    PopulationAllocation,
    _build_allocation_result,
)
from .planning import (
    _build_planner_pass,
    _planner_inputs,
)
from .preflight import analyze_allocation_preflight
from .validation import (
    _validate_population_inputs,
    _validate_positive_integer,
)
from .verification import _constraint_violations


def allocate_population_target(
    specification: dict[str, Any],
    target: int,
    driver: str,
) -> PopulationAllocation:
    """Allocate a whole-model target across all SCALABLE entities."""

    target = _validate_positive_integer(target, "target")

    if not isinstance(driver, str) or not driver.strip():
        raise ValueError("driver must be a non-empty entity name.")

    driver = driver.strip()

    counts, scaling = _validate_population_inputs(specification)
    names = set(counts)

    if driver not in names:
        raise ValueError(
            f"Population driver '{driver}' does not exist in the specification."
        )

    affected = tuple(sorted(names))

    fixed = sorted(name for name in names if scaling[name] == "FIXED")
    scalable = sorted(name for name in names if scaling[name] == "SCALABLE")

    fixed_populations = {name: counts[name] for name in fixed}
    fixed_total = sum(fixed_populations.values())

    def result(
        populations: dict[str, int],
        status: PopulationAllocationStatus,
        reason: str | None,
        diagnostics: tuple[str, ...] = (),
    ) -> PopulationAllocation:
        return _build_allocation_result(
            target=target,
            driver=driver,
            populations=populations,
            counts=counts,
            fixed_total=fixed_total,
            scalable=scalable,
            affected=affected,
            status=status,
            reason=reason,
            diagnostics=diagnostics,
        )

    if scaling[driver] == "FIXED":
        return result(
            counts,
            PopulationAllocationStatus.INFEASIBLE,
            f"Population driver '{driver}' is FIXED. Select a SCALABLE entity.",
        )

    if not scalable:
        return result(
            counts,
            PopulationAllocationStatus.INFEASIBLE,
            "The specification contains no SCALABLE entities.",
        )

    if target < fixed_total:
        return result(
            counts,
            PopulationAllocationStatus.INFEASIBLE,
            f"Target {target:,} is below the fixed population total "
            f"of {fixed_total:,}.",
        )

    analysis, preflight_reason, preflight_diagnostics = analyze_allocation_preflight(
        specification
    )
    if preflight_reason:
        return result(
            counts,
            PopulationAllocationStatus.UNRESOLVED,
            preflight_reason,
            preflight_diagnostics,
        )

    # ---------------------------------------------------------------
    # PASS 1: derive minimums.
    #
    # Every SCALABLE entity is seeded at 1. This allows population-
    # dependent relationship rules to become visible to the planner.
    #
    # FIXED entities retain their actual declared populations.
    #
    # IMPORTANT: maximums from this pass must NOT be used. A scalable
    # parent seeded at 1 could otherwise create a false child maximum
    # of 1.
    # ---------------------------------------------------------------

    try:
        minimum_plan = _build_planner_pass(
            specification=specification,
            counts=counts,
            scaling=scaling,
            scalable_mode="BASELINE_ONE",
        )
    except (KeyError, TypeError, ValueError) as exc:
        return result(
            counts,
            PopulationAllocationStatus.UNRESOLVED,
            "The population planner could not derive minimum allocation bounds.",
            (f"Minimum derivation: {exc}",),
        )

    minimums: dict[str, int] = {
        name: max(1, minimum_plan.minimums.get(name, 0)) for name in scalable
    }

    # ---------------------------------------------------------------
    # PASS 2: derive maximums.
    #
    # SCALABLE entities are AUTO. Only FIXED parent populations can
    # establish finite capacity limits for SCALABLE child entities.
    #
    # IMPORTANT: minimums from this pass must NOT be used. Population-
    # dependent relationship minimums may disappear when populations
    # are AUTO.
    # ---------------------------------------------------------------

    try:
        maximum_plan = _build_planner_pass(
            specification=specification,
            counts=counts,
            scaling=scaling,
            scalable_mode="AUTO",
        )
    except (KeyError, TypeError, ValueError) as exc:
        return result(
            counts,
            PopulationAllocationStatus.UNRESOLVED,
            "The population planner could not derive maximum allocation bounds.",
            (f"Maximum derivation: {exc}",),
        )

    maximums: dict[str, int | None] = {
        name: maximum_plan.maximums[name]
        for name in scalable
        if name in maximum_plan.maximums
    }

    # ---------------------------------------------------------------
    # Validate the combined bounds.
    # ---------------------------------------------------------------

    contradictory_bounds = contradictory_population_bounds(
        scalable,
        minimums,
        maximums,
    )

    if contradictory_bounds:
        diagnostics = tuple(
            f"{name} has derived minimum {minimum:,} greater than maximum {maximum:,}."
            for name, minimum, maximum in contradictory_bounds
        )

        candidate = dict(fixed_populations)
        candidate.update(minimums)

        return result(
            candidate,
            PopulationAllocationStatus.INFEASIBLE,
            "One or more SCALABLE entities have contradictory derived "
            "population bounds.",
            diagnostics,
        )

    # FIXED entities cannot be changed to satisfy derived bounds.
    #
    # Minimums come from the baseline-one pass.
    # Maximums come from the AUTO pass.
    fixed_bound_violations = fixed_population_bound_violations(
        fixed,
        counts,
        minimum_plan,
        maximum_plan,
    )

    if fixed_bound_violations:
        candidate = dict(fixed_populations)
        candidate.update(minimums)

        return result(
            candidate,
            PopulationAllocationStatus.INFEASIBLE,
            "One or more FIXED populations violate derived population bounds.",
            tuple(fixed_bound_violations),
        )

    # ---------------------------------------------------------------
    # Allocate the target using the existing integer solver.
    # ---------------------------------------------------------------

    try:
        allocation = execute_population_allocation(
            target=target,
            driver=driver,
            scalable=scalable,
            minimums=minimums,
            maximums=maximums,
            fixed_populations=fixed_populations,
            constraints=analysis.population_constraints,
        )
    except (TypeError, ValueError) as exc:
        return result(
            counts,
            PopulationAllocationStatus.UNRESOLVED,
            "The integer allocation solver could not process the derived bounds.",
            (str(exc),),
        )

    candidate = allocation.populations

    if not allocation.feasible:
        solver_status = getattr(
            allocation,
            "status",
            PopulationAllocationStatus.UNRESOLVED,
        )
        if solver_status not in {
            PopulationAllocationStatus.INFEASIBLE,
            PopulationAllocationStatus.UNRESOLVED,
        }:
            solver_status = PopulationAllocationStatus.UNRESOLVED
        return result(
            candidate,
            solver_status,
            allocation.reason,
            (
                f"Derived minimum total: {allocation.minimum_total:,}.",
                (
                    "Derived maximum total: unbounded."
                    if allocation.maximum_total is None
                    else (f"Derived maximum total: {allocation.maximum_total:,}.")
                ),
            ),
        )

    if allocation.allocated_total != target:
        return result(
            candidate,
            PopulationAllocationStatus.UNRESOLVED,
            "The allocation solver did not produce the requested exact total.",
            (
                f"Requested total: {target:,}.",
                f"Allocated total: {allocation.allocated_total:,}.",
            ),
        )

    # ---------------------------------------------------------------
    # Independent verification.
    #
    # Derived bounds are necessary conditions. They are not a
    # substitute for checking the candidate against the supported
    # population constraints.
    # ---------------------------------------------------------------

    violations = _constraint_violations(
        candidate,
        analysis.population_constraints,
    )

    if violations:
        return result(
            candidate,
            PopulationAllocationStatus.UNRESOLVED,
            "The candidate meets the derived bounds but failed the "
            "independent population-constraint verification.",
            tuple(violations),
        )

    return result(candidate, PopulationAllocationStatus.FEASIBLE, None)
