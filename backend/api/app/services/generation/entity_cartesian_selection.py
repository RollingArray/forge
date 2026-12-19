"""Deterministic Cartesian Index Selection

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides deterministic selection of unique positions from a Cartesian candidate space.

Responsibilities:
-----------------
- Calculate permutation multipliers coprime with the candidate-space size.
- Select unique Cartesian indexes for a requested generation chunk.
- Keep selection deterministic across chunk boundaries and resume operations."""

import random


def permutation_multiplier(candidate_count: int) -> int:
    """Return a multiplier coprime with the candidate-space size."""
    if candidate_count <= 1:
        return 1

    from math import gcd

    multiplier = candidate_count - 1
    while gcd(multiplier, candidate_count) != 1:
        multiplier -= 1
    return multiplier


def select_cartesian_indexes(
    *,
    seed: int,
    permutation_multiplier,
    candidate_count: int,
    row_start: int,
    row_count: int,
    target_rows: int,
) -> list[int]:
    """Select unique Cartesian positions for the requested chunk."""
    if row_count == 0:
        return []

    if target_rows >= candidate_count:
        return list(range(row_start, row_start + row_count))

    multiplier = permutation_multiplier(candidate_count)
    permutation_random = random.Random(seed ^ candidate_count)
    offset = permutation_random.randrange(candidate_count)

    return [
        (offset + multiplier * row_index) % candidate_count
        for row_index in range(row_start, row_start + row_count)
    ]
