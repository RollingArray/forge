"""Mandatory Identity Components

Author:
-------
Ranjoy Sen

Purpose:
--------
Resolves mandatory and ONE_TO_ONE identity components for entity generation.

Responsibilities:
-----------------
- Resolve identity component indexes from relationship assignments.
- Apply mandatory and unique-parent assignment information.
- Validate component availability using the configured generation error type."""

from typing import Any


def resolve_mandatory_components(
    *,
    components: list[tuple[tuple[str, ...], list[Any]]],
    mandatory_assignments: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]],
    unique_parent_assignments: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]],
    identity_fields: tuple[str, ...],
    allocation_plan: dict[str, Any] | None,
    error_type: type[Exception],
) -> dict[int, list[int]]:
    EntityGenerationError = error_type

    if allocation_plan is not None and 'mandatory_components' in allocation_plan:
        mandatory_components = allocation_plan['mandatory_components']
    else:
        mandatory_components: dict[int, list[int]] = {}
        component_value_indexes: dict[int, dict[tuple[Any, ...], int]] = {}

        def get_component_value_indexes(component_index: int) -> dict[tuple[Any, ...], int]:
            indexes = component_value_indexes.get(component_index)
            if indexes is None:
                component_values = components[component_index][1]
                indexes = {tuple(value): index for index, value in enumerate(component_values)}
                component_value_indexes[component_index] = indexes
            return indexes
        for child_fields, parent_keys in mandatory_assignments:
            if not set(child_fields).issubset(identity_fields):
                continue
            matching_components = [index for index, (component_fields, _) in enumerate(components) if component_fields == child_fields]
            if len(matching_components) != 1:
                raise EntityGenerationError(f'Mandatory identity relationship {child_fields} does not resolve to exactly one identity allocation component.')
            component_index = matching_components[0]
            component_values = components[component_index][1]
            value_indexes = get_component_value_indexes(component_index)
            parent_indexes: list[int] = []
            for parent_key in parent_keys:
                normalized_key = tuple(parent_key)
                if normalized_key not in value_indexes:
                    raise EntityGenerationError(f'Mandatory parent key {normalized_key} is missing from identity component {child_fields}.')
                parent_indexes.append(value_indexes[normalized_key])
            if component_index in mandatory_components:
                if mandatory_components[component_index] != parent_indexes:
                    raise EntityGenerationError(f'Conflicting relationship constraints cannot allocate the same identity component: {child_fields}.')
            else:
                mandatory_components[component_index] = parent_indexes
        for child_fields, parent_keys in unique_parent_assignments:
            if not set(child_fields).issubset(identity_fields):
                continue
            matching_components = [index for index, (component_fields, _) in enumerate(components) if component_fields == child_fields]
            if len(matching_components) != 1:
                raise EntityGenerationError(f'ONE_TO_ONE identity relationship {child_fields} does not resolve to exactly one identity allocation component.')
            component_index = matching_components[0]
            component_values = components[component_index][1]
            value_indexes = get_component_value_indexes(component_index)
            parent_indexes: list[int] = []
            for parent_key in parent_keys:
                normalized_key = tuple(parent_key)
                if normalized_key not in value_indexes:
                    raise EntityGenerationError(f'ONE_TO_ONE parent key {normalized_key} is missing from identity component {child_fields}.')
                parent_indexes.append(value_indexes[normalized_key])
            if len(set(parent_indexes)) != len(parent_indexes):
                raise EntityGenerationError(f'ONE_TO_ONE relationship contains duplicate parent keys for identity component {child_fields}.')
            if component_index in mandatory_components:
                if mandatory_components[component_index] != parent_indexes:
                    raise EntityGenerationError(f'Conflicting mandatory and ONE_TO_ONE assignments for identity component {child_fields}.')
            else:
                mandatory_components[component_index] = parent_indexes
        if allocation_plan is not None:
            allocation_plan['mandatory_components'] = mandatory_components
    return mandatory_components
