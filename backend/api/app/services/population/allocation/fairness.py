"""Bounded fairness-tail allocation.

Author:
-------
Ranjoy Sen

Purpose:
--------
Complete integer population allocations after weighted waterline search.

Responsibilities:
-----------------
- Apply bounded residual allocation steps.
- Generate constraint-closed incremental candidates.
- Select deterministic weighted-fairness moves.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Mapping

from .constraints import _close_constraints


def _allocate_fairness_tail(
    current: dict[str, int],
    remaining: int,
    *,
    priorities: Mapping[str, int],
    maximums: Mapping[str, int | None],
    scalable_names: set[str],
    constraints: tuple[tuple, ...],
    target: int,
) -> tuple[dict[str, int], int, int, int]:
    """Allocate residual rows using bounded deterministic fairness steps."""
    max_tail_steps = min(
        4_096,
        max(256, 8 * len(scalable_names) + 4 * len(constraints)),
    )
    steps = 0

    while remaining > 0 and steps < max_tail_steps:
        steps += 1
        moves: list[tuple[Fraction, int, str, dict[str, int], int]] = []

        for name in sorted(scalable_names):
            maximum = maximums.get(name)
            if maximum is not None and current[name] >= maximum:
                continue

            proposed = dict(current)
            proposed[name] += 1

            candidate, reason = _close_constraints(
                proposed,
                scalable_names=scalable_names,
                maximums=maximums,
                constraints=constraints,
                target=target,
            )

            if candidate is None or reason is not None:
                continue

            cost = sum(candidate.values()) - sum(current.values())
            if 0 < cost <= remaining:
                moves.append(
                    (
                        Fraction(current[name], priorities[name]),
                        -priorities[name],
                        name,
                        candidate,
                        cost,
                    )
                )

        if not moves:
            break

        _, _, _, selected, cost = min(
            moves,
            key=lambda item: (item[0], item[1], item[2]),
        )
        current = selected
        remaining -= cost

    return current, remaining, steps, max_tail_steps
