"""Entity Foreign-Key Identity Allocation

Author:
-------
Ranjoy Sen

Purpose:
--------
Allocates identity values for an entity using its foreign-key and relationship assignments.

Responsibilities:
-----------------
- Resolve identity values from parent key spaces in the generation context.
- Allocate identity values for the requested row range.
- Apply mandatory and unique-parent assignments during allocation.
- Use allocation plans to preserve consistent chunk selection."""

from typing import Any
from app.services.generation.engine.context import GenerationContext


def allocate_fk_identity(*, error_type, local_identity_values, select_mandatory_cartesian_indexes, select_cartesian_indexes, target_rows: int, row_start: int, row_count: int, identity_fields: tuple[str, ...], foreign_keys: list[dict[str, Any]], context: GenerationContext, fields: list[dict[str, Any]] | None=None, mandatory_assignments: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]] | None=None, unique_parent_assignments: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]] | None=None, allocation_plan: dict[str, Any] | None=None) -> list[dict[str, Any]]:
    """Allocate identity values for one generation chunk."""
    if row_count == 0 or not identity_fields:
        return [{} for _ in range(row_count)]
    identity_set = set(identity_fields)
    if allocation_plan is not None and 'components' in allocation_plan:
        components = allocation_plan['components']
        candidate_count = allocation_plan['candidate_count']
    else:
        fields_by_name = {field['name']: field for field in fields or []}
        components: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]] = []
        covered_fields: set[str] = set()
        composite_fks = [foreign_key for foreign_key in foreign_keys if len(foreign_key['child_fields']) > 1]
        for foreign_key in composite_fks:
            child_fields = tuple(foreign_key['child_fields'])
            if not set(child_fields).issubset(identity_set):
                continue
            parent_keys = context.get_key_space(entity_name=foreign_key['parent_entity'], fields=tuple(foreign_key['parent_fields']))
            indexed_parent_keys = context.get_indexed_key_space(entity_name=foreign_key['parent_entity'], fields=tuple(foreign_key['parent_fields']))
            if not parent_keys or not indexed_parent_keys:
                raise error_type(f'Cannot allocate identity for composite FK: {child_fields}')
            components.append((child_fields, list(indexed_parent_keys)))
            covered_fields.update(child_fields)
        for foreign_key in foreign_keys:
            child_fields = tuple(foreign_key['child_fields'])
            if len(child_fields) != 1:
                continue
            child_field = child_fields[0]
            if child_field not in identity_set:
                continue
            if child_field in covered_fields:
                continue
            parent_keys = context.get_key_space(entity_name=foreign_key['parent_entity'], fields=tuple(foreign_key['parent_fields']))
            indexed_parent_keys = context.get_indexed_key_space(entity_name=foreign_key['parent_entity'], fields=tuple(foreign_key['parent_fields']))
            if not parent_keys or not indexed_parent_keys:
                raise error_type(f'Cannot allocate identity for FK: {child_field}')
            components.append((child_fields, list(indexed_parent_keys)))
            covered_fields.add(child_field)
        for field_name in identity_fields:
            if field_name in covered_fields:
                continue
            field = fields_by_name.get(field_name)
            if field is None:
                raise error_type(f'Identity field {field_name!r} is missing from the entity fields.')
            values = local_identity_values(field=field, target_rows=target_rows)
            components.append(((field_name,), values))
            covered_fields.add(field_name)
        if covered_fields != identity_set:
            raise error_type(f'Unable to cover all identity fields for {identity_fields}')
        component_sizes = [len(values) for _, values in components]
        candidate_count = 1
        for size in component_sizes:
            candidate_count *= size
        if target_rows > candidate_count:
            raise error_type(f'Requested {target_rows} rows but only {candidate_count} unique identity combinations are available.')
        if allocation_plan is not None:
            allocation_plan['components'] = components
            allocation_plan['candidate_count'] = candidate_count
    if not components:
        return [{} for _ in range(target_rows)]
    mandatory_identity_assignments = mandatory_assignments or []
    unique_identity_assignments = unique_parent_assignments or []
    has_constrained_identity = any((set(child_fields).issubset(identity_set) for child_fields, _ in mandatory_identity_assignments)) or any((set(child_fields).issubset(identity_set) for child_fields, _ in unique_identity_assignments))
    if has_constrained_identity:
        selected_indexes = select_mandatory_cartesian_indexes(components=components, mandatory_assignments=mandatory_identity_assignments, unique_parent_assignments=unique_identity_assignments, candidate_count=candidate_count, row_start=row_start, row_count=row_count, target_rows=target_rows, identity_fields=identity_fields, allocation_plan=allocation_plan)
    else:
        selected_indexes = select_cartesian_indexes(candidate_count=candidate_count, row_start=row_start, row_count=row_count, target_rows=target_rows)
    candidates: list[dict[str, Any]] = []
    for flat_index in selected_indexes:
        row: dict[str, Any] = {}
        remaining = flat_index
        for component_index in range(len(components) - 1, -1, -1):
            component_fields, values = components[component_index]
            size = len(values)
            value_index = remaining % size
            remaining //= size
            key = values[value_index]
            if len(component_fields) == 1 and (not isinstance(key, tuple)):
                key_values = (key,)
            else:
                key_values = key
            for field, value in zip(component_fields, key_values, strict=True):
                row[field] = value
        candidates.append(row)
    return candidates
