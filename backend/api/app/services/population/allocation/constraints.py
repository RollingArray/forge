"""File: constraints.py

Allocation Constraint Processing

Author:
-------
Ranjoy Sen

Purpose:
--------
Compile, validate, and close population allocation constraints.

Responsibilities:
-----------------
- Compile domain constraints into solver-ready representations.
- Verify population allocations against supported constraints.
- Apply deterministic constraint closure and coordinate parent repairs.
"""


from __future__ import annotations

from math import prod

from typing import Mapping, Sequence

from .repair import (
    _INFEASIBLE_REPAIR,
    _identity_parent_repair,
)


def _compile_population_constraints(constraints: Sequence[object]) -> tuple[tuple, ...]:
    return tuple(
        (
            getattr(item, "kind", None),
            getattr(item, "entity", None),
            tuple(getattr(item, "related_entities", ())),
            getattr(item, "multiplier", 1),
        )
        for item in constraints
    )

def _constraint_violations(
    populations: Mapping[str, int], constraints: Sequence[object]
) -> list[str]:
    """Independently verify every supported population-level constraint."""
    violations: list[str] = []
    for kind, entity, related, multiplier in _compile_population_constraints(constraints):
        if entity not in populations:
            violations.append(f"Constraint references unknown entity {entity!r}.")
            continue
        value = populations[entity]
        if kind == "PARENT_REQUIRED_FOR_POSITIVE_CHILD":
            if value > 0:
                for parent in related:
                    if parent not in populations or populations[parent] <= 0:
                        violations.append(f"{entity} requires a positive {parent} population.")
        elif kind == "CHILD_AT_LEAST_PARENT":
            if related and (related[0] not in populations or value < populations[related[0]]):
                violations.append(f"{entity} must have at least as many rows as {related[0]}.")
        elif kind == "CHILD_AT_MOST_PARENT":
            if related and (related[0] not in populations or value > populations[related[0]]):
                violations.append(f"{entity} cannot exceed the population of {related[0]}.")
        elif kind == "IDENTITY_CAPACITY":
            if isinstance(multiplier, bool) or not isinstance(multiplier, int) or multiplier < 0:
                violations.append(f"{entity} has an invalid identity-capacity multiplier.")
                continue
            if any(parent not in populations for parent in related):
                violations.append(f"{entity} identity capacity references an unknown parent.")
                continue
            capacity = multiplier * prod(populations[parent] for parent in related)
            if value > capacity:
                violations.append(
                    f"{entity} exceeds its derived identity capacity of {capacity:,}."
                )
        else:
            violations.append(f"Unsupported population constraint kind: {kind}.")
    return violations


def _close_constraints(
    populations: Mapping[str, int],
    *,
    scalable_names: set[str],
    maximums: Mapping[str, int | None],
    constraints: tuple[tuple, ...],
    target: int,
) -> tuple[dict[str, int] | None, str | None]:
    """Apply monotonic constraint closure; never grows fixed populations."""
    result = dict(populations)
    max_passes = max(8, 4 * (len(constraints) + len(result) + 1))
    for _ in range(max_passes):
        changed = False
        for kind, entity, related, multiplier in constraints:
            if entity not in result or any(parent not in result for parent in related):
                return None, "UNRESOLVED: a constraint references an unknown entity."
            required: dict[str, int] = {}
            value = result[entity]
            if kind == "PARENT_REQUIRED_FOR_POSITIVE_CHILD":
                if value > 0:
                    required.update({parent: max(1, result[parent]) for parent in related})
            elif kind == "CHILD_AT_LEAST_PARENT":
                if related:
                    required[entity] = max(value, result[related[0]])
            elif kind == "CHILD_AT_MOST_PARENT":
                if related:
                    parent = related[0]
                    required[parent] = max(result[parent], value)
            elif kind == "IDENTITY_CAPACITY":
                if isinstance(multiplier, bool) or not isinstance(multiplier, int) or multiplier < 0:
                    return None, "UNRESOLVED: invalid identity-capacity multiplier."
                capacity = multiplier * prod(result[parent] for parent in related)
                if value > capacity:
                    repaired = _identity_parent_repair(
                        child_value=value,
                        related=related,
                        multiplier=multiplier,
                        candidate=result,
                        scalable=scalable_names,
                        maximums=maximums,
                        budget=max(0, target - sum(result.values())),
                    )
                    if repaired is _INFEASIBLE_REPAIR:
                        return None, "INFEASIBLE: maximum supported parent keyspaces cannot satisfy identity capacity."
                    if repaired is None:
                        return None, "UNRESOLVED: identity capacity cannot be repaired within the target and supported bounds."
                    if repaired != result:
                        result = repaired
                        changed = True
            else:
                return None, f"UNRESOLVED: unsupported population constraint kind {kind!r}."

            for name, wanted in required.items():
                if wanted <= result[name]:
                    continue
                if name not in scalable_names:
                    return None, f"INFEASIBLE: constraint requires increasing fixed entity {name}."
                maximum = maximums.get(name)
                if maximum is not None and wanted > maximum:
                    return None, f"INFEASIBLE: constraint requires {name}={wanted}, above maximum {maximum}."
                result[name] = wanted
                changed = True

            if sum(result.values()) > target:
                return None, "UNRESOLVED: constraint closure exceeds the remaining target budget."
        if not changed:
            return result, None
    return None, "UNRESOLVED: constraint closure exceeded its bounded propagation passes."
