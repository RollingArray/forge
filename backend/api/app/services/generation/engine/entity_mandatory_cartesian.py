"""Mandatory Cartesian Identity Selection

Author:
-------
Ranjoy Sen

Purpose:
--------
Selects deterministic Cartesian positions while preserving mandatory parent-key coverage.

Responsibilities:
-----------------
- Reserve Cartesian combinations for mandatory parent assignments.
- Select only the requested chunk without materializing preceding rows.
- Continue deterministic permutation selection after reserved combinations.
- Support resume selection from a global row position."""
from bisect import bisect_right
import random
from typing import Any
from app.services.generation.engine.entity_mandatory_components import resolve_mandatory_components

def select_mandatory_cartesian_indexes(seed, error_type, permutation_multiplier, *, components: list[tuple[tuple[str, ...], list[Any]]], mandatory_assignments: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]], unique_parent_assignments: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]], candidate_count: int, row_start: int, row_count: int, target_rows: int, identity_fields: tuple[str, ...], allocation_plan: dict[str, Any] | None=None) -> list[int]:
    """Select a bounded chunk while preserving mandatory parent coverage.

        Mandatory parent keys receive reserved Cartesian combinations at
        the beginning of the global row sequence. Remaining rows follow
        the existing deterministic permutation, excluding those reserved
        combinations.

        Only the requested chunk is materialized. Resume selection locates
        its position in the permutation without constructing prior rows.
        """
    component_sizes = [len(values) for _, values in components]
    mandatory_components = resolve_mandatory_components(components=components, mandatory_assignments=mandatory_assignments, unique_parent_assignments=unique_parent_assignments, identity_fields=identity_fields, allocation_plan=allocation_plan, error_type=error_type)
    if not mandatory_components:
        raise error_type('Mandatory identity allocation was requested without a matching identity component.')
    mandatory_prefix = max((len(indexes) for indexes in mandatory_components.values()))
    if mandatory_prefix > target_rows:
        raise error_type('Mandatory parent coverage exceeds the child population.')
    if mandatory_prefix > candidate_count:
        raise error_type('Mandatory parent coverage exceeds the available identity combinations.')
    if mandatory_prefix == target_rows:
        selected: list[int] = []
        seen_indexes: set[int] = set()
        chunk_end = row_start + row_count
        mandatory_end = min(chunk_end, mandatory_prefix)
        for row_index in range(row_start, mandatory_end):
            coordinates = [row_index % size for size in component_sizes]
            for component_index, parent_indexes in mandatory_components.items():
                if row_index < len(parent_indexes):
                    coordinates[component_index] = parent_indexes[row_index]
            flat_index = 0
            for coordinate, size in zip(coordinates, component_sizes, strict=True):
                flat_index = flat_index * size + coordinate
            if flat_index in seen_indexes:
                raise error_type('Mandatory parent coverage produced a duplicate identity combination.')
            seen_indexes.add(flat_index)
            selected.append(flat_index)
        return selected
    if allocation_plan is not None and 'reserved_position_data' in allocation_plan:
        offset, multiplier, reserved_positions, reserved_position_set = allocation_plan['reserved_position_data']
    else:
        permutation_random = random.Random(seed ^ candidate_count)
        offset = permutation_random.randrange(candidate_count)
        multiplier = permutation_multiplier(candidate_count)
        reserved_indexes: set[int] = set()
        for row_index in range(mandatory_prefix):
            coordinates = [row_index % size for size in component_sizes]
            for component_index, parent_indexes in mandatory_components.items():
                if row_index < len(parent_indexes):
                    coordinates[component_index] = parent_indexes[row_index]
            flat_index = 0
            for coordinate, size in zip(coordinates, component_sizes, strict=True):
                flat_index = flat_index * size + coordinate
            if flat_index in reserved_indexes:
                raise error_type('Mandatory parent coverage produced a duplicate identity combination.')
            reserved_indexes.add(flat_index)
        if candidate_count == 1:
            inverse_multiplier = 0
        else:
            inverse_multiplier = pow(multiplier, -1, candidate_count)
        reserved_positions = sorted(((reserved_index - offset) * inverse_multiplier % candidate_count for reserved_index in reserved_indexes))
        reserved_position_set = set(reserved_positions)
        if allocation_plan is not None:
            allocation_plan['reserved_position_data'] = (offset, multiplier, reserved_positions, reserved_position_set)
    selected: list[int] = []
    chunk_end = row_start + row_count
    mandatory_end = min(chunk_end, mandatory_prefix)
    for row_index in range(row_start, mandatory_end):
        coordinates = [row_index % size for size in component_sizes]
        for component_index, parent_indexes in mandatory_components.items():
            if row_index < len(parent_indexes):
                coordinates[component_index] = parent_indexes[row_index]
        flat_index = 0
        for coordinate, size in zip(coordinates, component_sizes, strict=True):
            flat_index = flat_index * size + coordinate
        selected.append(flat_index)
    first_remaining_row = max(row_start, mandatory_prefix)
    if first_remaining_row < chunk_end:
        available_index = first_remaining_row - mandatory_prefix
        required_available_count = available_index + 1
        low = 0
        high = candidate_count - 1
        while low < high:
            middle = (low + high) // 2
            available_count = middle + 1 - bisect_right(reserved_positions, middle)
            if available_count >= required_available_count:
                high = middle
            else:
                low = middle + 1
        permutation_position = low
        for _row_index in range(first_remaining_row, chunk_end):
            if permutation_position >= candidate_count:
                raise error_type('Unable to allocate enough unique identity combinations after mandatory parent coverage.')
            selected.append((offset + multiplier * permutation_position) % candidate_count)
            permutation_position += 1
            while permutation_position in reserved_position_set:
                permutation_position += 1
    return selected
