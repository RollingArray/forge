"""File: candidates.py

Allocation Candidate Generation

Author:
-------
Ranjoy Sen

Purpose:
--------
Generate constraint-closed population allocation candidates.

Responsibilities:
-----------------
- Build incremental growth candidates from a selected entity.
- Generate weighted waterline allocation candidates.
- Apply population constraints through the shared closure engine.
"""


from __future__ import annotations

from typing import Mapping, Sequence

from .constraints import (
    _close_constraints,
    _compile_population_constraints,
)

def _build_growth_candidate(
    seed: str,
    allocations: Mapping[str, int],
    maximums: Mapping[str, int | None],
    constraints: Sequence[object],
    fixed_populations: Mapping[str, int],
    max_added: int,
) -> dict[str, int] | None:
    """Compatibility helper: build one constraint-closed seed increment."""
    if seed not in allocations or max_added <= 0:
        return None
    base = dict(fixed_populations)
    base.update(allocations)
    maximum = maximums.get(seed)
    if maximum is not None and base[seed] >= maximum:
        return None
    proposed = dict(base)
    proposed[seed] += 1
    closed, reason = _close_constraints(
        proposed,
        scalable_names=set(allocations),
        maximums=maximums,
        constraints=_compile_population_constraints(constraints),
        target=sum(base.values()) + max_added,
    )
    if closed is None or reason is not None:
        return None
    if sum(closed.values()) - sum(base.values()) > max_added:
        return None
    return closed

def _waterline_candidate(
    base: Mapping[str, int],
    level: int,
    *,
    priorities: Mapping[str, int],
    maximums: Mapping[str, int | None],
    scalable_names: set[str],
    constraints: tuple[tuple, ...],
    target: int,
) -> dict[str, int] | None:
    proposed = dict(base)
    for name in sorted(scalable_names):
        wanted = level * priorities[name]
        maximum = maximums.get(name)
        if maximum is not None:
            wanted = min(wanted, maximum)
        proposed[name] = max(proposed[name], wanted)
    closed, reason = _close_constraints(
        proposed,
        scalable_names=scalable_names,
        maximums=maximums,
        constraints=constraints,
        target=target,
    )
    if closed is None or reason is not None or sum(closed.values()) > target:
        return None
    return closed
