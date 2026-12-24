"""Bounded-time, deterministic population allocation with constraint closure.

The fairness policy is a deterministic approximation to weighted max-min
fairness over normalized populations (population / priority). Hard population
constraints and exact-target verification take precedence over fairness.

Author:
-------
Ranjoy Sen

Purpose:
--------
Allocate integer entity populations while satisfying hard constraints and exact targets.

Responsibilities:
-----------------
- Validate population counts, entity names, and allocation constraints.
- Compile population constraints into solver-ready representations.
- Repair identity and parent population dependencies.
- Generate deterministic growth and weighted waterline candidates.
- Verify constraint closure and exact-target allocation results.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Mapping, Sequence

from .models import AllocationResult
from app.models.population_allocation_status_model import PopulationAllocationStatus

from .candidates import (
    _build_growth_candidate,
    _waterline_candidate,
)
from .constraints import (
    _INFEASIBLE_REPAIR,
    _close_constraints,
    _compile_population_constraints,
    _constraint_violations,
    _identity_parent_repair,
)


def _validate_count(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer.")
    if value < 0:
        raise ValueError(f"{name} cannot be negative.")
    return value


def _validate_names(names: Mapping[str, object], label: str) -> None:
    for name in names:
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{label} contains an invalid entity name.")


def allocate_integer_populations(
    *,
    target: int,
    minimums: Mapping[str, int],
    maximums: Mapping[str, int | None] | None = None,
    fixed: Mapping[str, int] | None = None,
    priorities: Mapping[str, int] | None = None,
    constraints: Sequence[object] = (),
) -> AllocationResult:
    """Allocate an exact target with bounded closure and weighted fairness."""
    target = _validate_count(target, "target")
    maximums = maximums or {}
    fixed = fixed or {}
    priorities = priorities or {}
    constraints = tuple(constraints)
    compiled = _compile_population_constraints(constraints)

    _validate_names(minimums, "minimums")
    _validate_names(maximums, "maximums")
    _validate_names(fixed, "fixed")
    _validate_names(priorities, "priorities")

    overlap = set(minimums) & set(fixed)
    if overlap:
        raise ValueError(
            "Entities cannot be both scalable and fixed: " + ", ".join(sorted(overlap))
        )
    unknown_maximums = set(maximums) - set(minimums)
    if unknown_maximums:
        raise ValueError(
            "Maximums supplied for unknown scalable entities: "
            + ", ".join(sorted(unknown_maximums))
        )
    unknown_priorities = set(priorities) - set(minimums)
    if unknown_priorities:
        raise ValueError(
            "Priorities supplied for unknown scalable entities: "
            + ", ".join(sorted(unknown_priorities))
        )

    normalized_maximums: dict[str, int | None] = {}
    normalized_priorities: dict[str, int] = {}
    for name, minimum in minimums.items():
        _validate_count(minimum, f"minimum for '{name}'")
        maximum = maximums.get(name)
        if maximum is not None:
            maximum = _validate_count(maximum, f"maximum for '{name}'")
            if maximum < minimum:
                raise ValueError(f"Maximum for '{name}' is below its minimum.")
        normalized_maximums[name] = maximum
        priority = priorities.get(name, 1)
        if isinstance(priority, bool) or not isinstance(priority, int) or priority <= 0:
            raise ValueError(f"Priority for '{name}' must be a positive integer.")
        normalized_priorities[name] = priority
    for name, value in fixed.items():
        _validate_count(value, f"fixed population for '{name}'")

    minimum_total = sum(fixed.values()) + sum(minimums.values())
    finite_maximum_total = sum(fixed.values())
    unbounded = False
    for name, maximum in normalized_maximums.items():
        if maximum is None:
            unbounded = True
        else:
            finite_maximum_total += maximum
    maximum_total = None if unbounded else finite_maximum_total

    initial = dict(fixed)
    initial.update(minimums)
    if target < minimum_total:
        return AllocationResult(
            target,
            initial,
            minimum_total,
            minimum_total,
            maximum_total,
            False,
            f"Target {target:,} is below the minimum required population of {minimum_total:,}.",
            PopulationAllocationStatus.INFEASIBLE,
        )
    if maximum_total is not None and target > maximum_total:
        capped = dict(fixed)
        capped.update({name: maximum for name, maximum in normalized_maximums.items()})
        return AllocationResult(
            target,
            capped,
            sum(capped.values()),
            minimum_total,
            maximum_total,
            False,
            f"Target {target:,} exceeds the maximum supported population of {maximum_total:,}.",
            PopulationAllocationStatus.INFEASIBLE,
        )

    scalable_names = set(minimums)
    closed, closure_reason = _close_constraints(
        initial,
        scalable_names=scalable_names,
        maximums=normalized_maximums,
        constraints=compiled,
        target=target,
    )
    if closed is None:
        status = (
            PopulationAllocationStatus.INFEASIBLE
            if closure_reason and closure_reason.startswith("INFEASIBLE:")
            else PopulationAllocationStatus.UNRESOLVED
        )
        return AllocationResult(
            target,
            initial,
            sum(initial.values()),
            minimum_total,
            maximum_total,
            False,
            closure_reason,
            status,
        )
    if sum(closed.values()) > target:
        return AllocationResult(
            target,
            closed,
            sum(closed.values()),
            minimum_total,
            maximum_total,
            False,
            "Minimum constraint closure exceeds the requested target.",
            PopulationAllocationStatus.INFEASIBLE,
        )

    # Integer normalized waterline. Binary search is logarithmic in target;
    # each candidate performs bounded constraint propagation.
    low, high = 0, target + 1
    best = closed
    while low + 1 < high:
        middle = (low + high) // 2
        candidate = _waterline_candidate(
            closed,
            middle,
            priorities=normalized_priorities,
            maximums=normalized_maximums,
            scalable_names=scalable_names,
            constraints=compiled,
            target=target,
        )
        if candidate is not None and sum(candidate.values()) <= target:
            low = middle
            best = candidate
        else:
            high = middle

    current = dict(best)
    remaining = target - sum(current.values())
    # The waterline leaves a bounded rounding tail in ordinary use. A hard
    # operation cap prevents pathological priority inputs from creating a
    # row-by-row runtime proportional to the requested dataset size.
    max_tail_steps = min(
        4_096,
        max(256, 8 * len(scalable_names) + 4 * len(compiled)),
    )
    steps = 0
    while remaining > 0 and steps < max_tail_steps:
        steps += 1
        moves: list[tuple[Fraction, int, str, dict[str, int], int]] = []
        for name in sorted(scalable_names):
            maximum = normalized_maximums.get(name)
            if maximum is not None and current[name] >= maximum:
                continue
            proposed = dict(current)
            proposed[name] += 1
            candidate, reason = _close_constraints(
                proposed,
                scalable_names=scalable_names,
                maximums=normalized_maximums,
                constraints=compiled,
                target=target,
            )
            if candidate is None or reason is not None:
                continue
            cost = sum(candidate.values()) - sum(current.values())
            if 0 < cost <= remaining:
                moves.append(
                    (
                        Fraction(current[name], normalized_priorities[name]),
                        -normalized_priorities[name],
                        name,
                        candidate,
                        cost,
                    )
                )
        if not moves:
            break
        _, _, _, selected, cost = min(
            moves, key=lambda item: (item[0], item[1], item[2])
        )
        current = selected
        remaining -= cost

    allocated_total = sum(current.values())
    violations = _constraint_violations(current, constraints)
    fixed_changed = any(current.get(name) != value for name, value in fixed.items())
    bounds_violated = any(
        current.get(name, 0) < minimums[name]
        or (
            normalized_maximums[name] is not None
            and current.get(name, 0) > normalized_maximums[name]
        )
        for name in minimums
    )
    exact = allocated_total == target
    if exact and not violations and not fixed_changed and not bounds_violated:
        return AllocationResult(
            target,
            current,
            allocated_total,
            minimum_total,
            maximum_total,
            True,
            None,
            PopulationAllocationStatus.FEASIBLE,
        )

    reason = (
        f"The bounded allocator established {allocated_total:,} of {target:,} requested rows. "
        "It could not establish an exact valid allocation within its bounded fairness tail."
    )
    if violations:
        reason += " " + " ".join(violations)
    if steps >= max_tail_steps and remaining > 0:
        reason += " The bounded residual-step budget was exhausted."
    return AllocationResult(
        target,
        current,
        allocated_total,
        minimum_total,
        maximum_total,
        False,
        reason,
        PopulationAllocationStatus.UNRESOLVED,
    )
