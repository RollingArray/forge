"""Entity Generation Flow

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates chunked generation of an entity using the FORGE generation context.

Responsibilities:
-----------------
- Prepare relationship assignments before generating entity rows.
- Delegate entity generation using the supplied context and configuration.
- Forward chunk lifecycle, progress and field activity callbacks."""

from __future__ import annotations

from typing import Any, Callable

from app.models.generation_log_model import GenerationLogStatus
from app.services.generation.engine.context import GenerationContext
from app.services.generation.engine.entity_relationship_preparation import (
    prepare_relationship_assignments,
)


def generate_entity(generator, *, entity: dict[str, Any], foreign_keys: list[dict[str, Any]], context: GenerationContext, mandatory_relationships: list[dict[str, Any]] | None=None, one_to_one_relationships: list[dict[str, Any]] | None=None, chunk_size: int=50, start_chunk: int=1, chunk_numbers: list[int] | tuple[int, ...] | None=None, on_chunk_start: Callable[[str, int, int, int], None] | None=None, on_chunk_completed: Callable[[str, int, int, int, list[dict[str, Any]]], None] | None=None, on_chunk_progress: Callable[[str, int, int, int], None] | None=None, on_field_activity: Callable[[str, int, str, GenerationLogStatus], None] | None=None, error_type) -> int:
    """Generate the configured population in bounded execution chunks."""
    entity_name = entity['name']
    population = entity.get('population') or {}
    target_rows = population.get('count', 0)
    if target_rows < 0:
        raise error_type(f'Negative population for {entity_name}: {target_rows}')
    if chunk_size <= 0:
        raise error_type('Generation chunk size must be greater than zero.')
    if start_chunk <= 0:
        raise error_type('Generation start chunk must be greater than zero.')
    fields = entity.get('fields') or []
    identity_fields = generator._identity_fields(entity=entity, fields=fields)
    mandatory_assignments, one_to_one_assignments = prepare_relationship_assignments(entity_name=entity_name, target_rows=target_rows, identity_fields=identity_fields, foreign_keys=foreign_keys, context=context, mandatory_relationships=mandatory_relationships, one_to_one_relationships=one_to_one_relationships, error_type=error_type)
    total_chunks = (target_rows + chunk_size - 1) // chunk_size if target_rows > 0 else 0
    generated_rows = 0
    if chunk_numbers is None:
        scheduled_chunk_numbers = range(start_chunk, total_chunks + 1)
    else:
        if start_chunk != 1:
            raise error_type('Specify either chunk_numbers or start_chunk, not both.')
        if not isinstance(chunk_numbers, (list, tuple)):
            raise error_type('chunk_numbers must be a list or tuple of positive integers.')
        validated_chunk_numbers: list[int] = []
        for chunk_number in chunk_numbers:
            if isinstance(chunk_number, bool) or not isinstance(chunk_number, int) or chunk_number <= 0:
                raise error_type('Every scheduled chunk number must be a positive integer.')
            if chunk_number > total_chunks:
                raise error_type(f'Scheduled chunk {chunk_number} exceeds the total chunk count {total_chunks}.')
            validated_chunk_numbers.append(chunk_number)
        if len(set(validated_chunk_numbers)) != len(validated_chunk_numbers):
            raise error_type('chunk_numbers must not contain duplicates.')
        if validated_chunk_numbers != sorted(validated_chunk_numbers):
            raise error_type('chunk_numbers must be in strictly increasing order.')
        scheduled_chunk_numbers = tuple(validated_chunk_numbers)
    allocation_plan: dict[str, Any] = {}
    for chunk_number in scheduled_chunk_numbers:
        chunk_start = (chunk_number - 1) * chunk_size
        chunk_end = min(chunk_start + chunk_size, target_rows)
        if on_chunk_start is not None:
            on_chunk_start(entity_name, chunk_number, chunk_start, chunk_end)
        identity_rows = generator._allocate_fk_identity(target_rows=target_rows, row_start=chunk_start, row_count=chunk_end - chunk_start, identity_fields=identity_fields, foreign_keys=foreign_keys, context=context, fields=fields, mandatory_assignments=mandatory_assignments, unique_parent_assignments=one_to_one_assignments, allocation_plan=allocation_plan)
        for local_index, row_index in enumerate(range(chunk_start, chunk_end)):
            for child_fields, parent_keys in mandatory_assignments:
                if set(child_fields).issubset(identity_fields):
                    continue
                if row_index >= len(parent_keys):
                    continue
                parent_key = parent_keys[row_index]
                for child_field, value in zip(child_fields, parent_key, strict=True):
                    identity_rows[local_index][child_field] = value
            for child_fields, parent_keys in one_to_one_assignments:
                if set(child_fields).issubset(identity_fields):
                    continue
                parent_key = parent_keys[row_index]
                for child_field, value in zip(child_fields, parent_key, strict=True):
                    identity_rows[local_index][child_field] = value
        chunk_rows: list[dict[str, Any]] = []
        if on_field_activity is not None:
            for field in fields:
                on_field_activity(entity_name, chunk_number, field['name'], GenerationLogStatus.STARTED)
        for local_index, row_index in enumerate(range(chunk_start, chunk_end)):
            row = generator._row_generator.generate_row(entity_name=entity_name, fields=fields, foreign_keys=foreign_keys, context=context, row_number=row_index + 1, chunk_number=chunk_number, initial_values=identity_rows[local_index])
            chunk_rows.append(row)
            if on_chunk_progress is not None:
                on_chunk_progress(entity_name, chunk_number, len(chunk_rows), chunk_end - chunk_start)
        if on_field_activity is not None:
            for field in fields:
                on_field_activity(entity_name, chunk_number, field['name'], GenerationLogStatus.COMPLETED)
        generated_rows += len(chunk_rows)
        context.add_rows(entity_name=entity_name, rows=chunk_rows, identity_fields=identity_fields, row_start=chunk_start)
        if on_chunk_completed is not None:
            on_chunk_completed(entity_name, chunk_number, total_chunks, generated_rows, chunk_rows)
    return generated_rows
