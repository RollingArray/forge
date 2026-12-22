"""File: repair.py

Allocation Identity Repair

Author:
-------
Ranjoy Sen

Purpose:
--------
Repair parent populations to satisfy identity capacity requirements.

Responsibilities:
-----------------
- Calculate parent keyspace capacity for identity constraints.
- Determine bounded integer parent population adjustments.
- Respect scalability, maximums, and remaining allocation budgets.
"""


from __future__ import annotations

from fractions import Fraction

from math import prod
from typing import Mapping

_INFEASIBLE_REPAIR = object()

def _identity_parent_repair(
    *,
    child_value: int,
    related: tuple[str, ...],
    multiplier: int,
    candidate: dict[str, int],
    scalable: set[str],
    maximums: Mapping[str, int | None],
    budget: int,
) -> dict[str, int] | None | object:
    """Find a low-cost integer parent-keyspace repair within ``budget``.

    Repeated parents remain repeated through their exponent. The common
    enterprise case has one or two distinct parent keyspaces; the general
    bounded water-fill below handles additional dimensions deterministically.
    """
    if multiplier < 0:
        return _INFEASIBLE_REPAIR
    if not related:
        return _INFEASIBLE_REPAIR if child_value > multiplier else dict(candidate)
    multiplicities: dict[str, int] = {}
    for parent in related:
        if parent not in candidate:
            return None
        multiplicities[parent] = multiplicities.get(parent, 0) + 1

    adjustable = [name for name in sorted(multiplicities) if name in scalable]
    if not adjustable:
        capacity = multiplier * prod(candidate[name] ** exponent for name, exponent in multiplicities.items())
        return _INFEASIBLE_REPAIR if child_value > capacity else dict(candidate)

    fixed_factor = multiplier
    for name, exponent in multiplicities.items():
        if name not in adjustable:
            fixed_factor *= candidate[name] ** exponent
    if fixed_factor <= 0:
        return _INFEASIBLE_REPAIR

    def capacity_after(additions: int) -> tuple[int, dict[str, int]]:
        """Approximate the maximum Cartesian product for a fixed cost in O(d)."""
        values = {name: candidate[name] for name in adjustable}
        if additions <= 0:
            capacity = fixed_factor
            for name in adjustable:
                capacity *= values[name] ** multiplicities[name]
            return capacity, values

        # Continuous optimum for product maximization under a sum budget:
        # each uncapped dimension approaches population / exponent = lambda.
        # Bisection is logarithmic in numeric range and independent of rows.
        upper = max(
            Fraction(
                maximums[name]
                if maximums.get(name) is not None
                else candidate[name] + additions,
                multiplicities[name],
            )
            for name in adjustable
        ) + additions + 1
        lower = Fraction(0, 1)
        for _ in range(72):
            level = (lower + upper) / 2
            used = 0
            for name in adjustable:
                wanted = max(candidate[name], int(level * multiplicities[name]))
                maximum = maximums.get(name)
                if maximum is not None:
                    wanted = min(wanted, maximum)
                used += wanted - candidate[name]
            if used <= additions:
                lower = level
            else:
                upper = level

        used = 0
        for name in adjustable:
            wanted = max(candidate[name], int(lower * multiplicities[name]))
            maximum = maximums.get(name)
            if maximum is not None:
                wanted = min(wanted, maximum)
            values[name] = wanted
            used += wanted - candidate[name]

        # At most one rounding unit per distinct dimension is normally left.
        # Spend any remaining budget using exact marginal-product comparisons.
        remaining = additions - used
        while remaining > 0:
            choices: list[tuple[int, int, str]] = []
            for name in adjustable:
                maximum = maximums.get(name)
                if maximum is not None and values[name] >= maximum:
                    continue
                exponent = multiplicities[name]
                choices.append(((values[name] + 1) ** exponent,
                                max(1, values[name]) ** exponent, name))
            if not choices:
                break
            selected = choices[0]
            for choice in choices[1:]:
                left = choice[0] * selected[1]
                right = selected[0] * choice[1]
                if left > right or (left == right and choice[2] < selected[2]):
                    selected = choice
            values[selected[2]] += 1
            remaining -= 1

        capacity = fixed_factor
        for name in adjustable:
            capacity *= values[name] ** multiplicities[name]
        return capacity, values

    current_capacity = multiplier * prod(candidate[name] ** exponent for name, exponent in multiplicities.items())
    if child_value <= current_capacity:
        return dict(candidate)

    # Determine whether the maximum bounded parent keyspace can ever suffice.
    maximum_values = dict(candidate)
    for name in adjustable:
        maximum = maximums.get(name)
        if maximum is None:
            maximum_values[name] = candidate[name] + budget
        else:
            maximum_values[name] = maximum
    maximum_capacity = multiplier * prod(
        maximum_values[name] ** exponent for name, exponent in multiplicities.items()
    )
    if maximum_capacity < child_value:
        return _INFEASIBLE_REPAIR

    low, high = 1, budget
    if high <= 0 or capacity_after(high)[0] < child_value:
        return None
    while low < high:
        middle = (low + high) // 2
        if capacity_after(middle)[0] >= child_value:
            high = middle
        else:
            low = middle + 1
    _, repaired = capacity_after(low)
    result = dict(candidate)
    result.update(repaired)
    return result
