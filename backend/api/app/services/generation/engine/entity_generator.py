"""Entity Generator

Author:
-------
Ranjoy Sen

Purpose:
--------
Generates and registers rows for an entity in the FORGE generation plan.

Responsibilities:
-----------------
- Coordinate entity row generation and chunk-level execution.
- Resolve mandatory relationship components and foreign-key identity assignments.
- Select deterministic Cartesian positions for generated identities.
- Validate locally generated identity values and uniqueness."""
from __future__ import annotations

import random
from bisect import bisect_right
from itertools import product
from typing import Any, Callable

from app.models.generation_log_model import GenerationLogStatus
from app.services.generation.engine.context import GenerationContext
from app.services.generation.engine.entity_cartesian_selection import (
    permutation_multiplier as calculate_permutation_multiplier,
)
from app.services.generation.engine.entity_cartesian_selection import (
    select_cartesian_indexes,
)
from app.services.generation.engine.entity_generation_flow import generate_entity
from app.services.generation.engine.entity_identity_allocation import (
    allocate_fk_identity,
)
from app.services.generation.engine.entity_identity_values import (
    local_identity_values,
    validate_identity_uniqueness,
)
from app.services.generation.engine.entity_mandatory_cartesian import (
    select_mandatory_cartesian_indexes,
)
from app.services.generation.engine.entity_mandatory_components import (
    resolve_mandatory_components,
)
from app.services.generation.engine.row_generator import RowGenerator


class EntityGenerationError(ValueError):
    """Raised when an entity cannot be generated."""

class EntityGenerator:
    """Generate and register rows for one entity."""

    def __init__(self, *, seed: int) -> None:
        self._seed = seed
        self._random = random.Random(seed)
        self._row_generator = RowGenerator(seed=seed)

    def generate(self, *, entity: dict[str, Any], foreign_keys: list[dict[str, Any]], context: GenerationContext, mandatory_relationships: list[dict[str, Any]] | None=None, one_to_one_relationships: list[dict[str, Any]] | None=None, chunk_size: int=50, start_chunk: int=1, chunk_numbers: list[int] | tuple[int, ...] | None=None, on_chunk_start: Callable[[str, int, int, int], None] | None=None, on_chunk_completed: Callable[[str, int, int, int, list[dict[str, Any]]], None] | None=None, on_chunk_progress: Callable[[str, int, int, int], None] | None=None, on_field_activity: Callable[[str, int, str, GenerationLogStatus], None] | None=None) -> int:
        return generate_entity(generator=self, error_type=EntityGenerationError, entity=entity, foreign_keys=foreign_keys, context=context, mandatory_relationships=mandatory_relationships, one_to_one_relationships=one_to_one_relationships, chunk_size=chunk_size, start_chunk=start_chunk, chunk_numbers=chunk_numbers, on_chunk_start=on_chunk_start, on_chunk_completed=on_chunk_completed, on_chunk_progress=on_chunk_progress, on_field_activity=on_field_activity)

    @staticmethod
    def _identity_fields(*, entity: dict[str, Any], fields: list[dict[str, Any]]) -> tuple[str, ...]:
        identity = entity.get('identity') or {}
        explicit_fields = identity.get('fields')
        if explicit_fields:
            return tuple(explicit_fields)
        return tuple((field['name'] for field in fields if field.get('identity')))

    def _allocate_fk_identity(self, *, target_rows: int, row_start: int, row_count: int, identity_fields: tuple[str, ...], foreign_keys: list[dict[str, Any]], context: GenerationContext, fields: list[dict[str, Any]] | None=None, mandatory_assignments: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]] | None=None, unique_parent_assignments: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]] | None=None, allocation_plan: dict[str, Any] | None=None) -> list[dict[str, Any]]:
        return allocate_fk_identity(error_type=EntityGenerationError, local_identity_values=self._local_identity_values, select_mandatory_cartesian_indexes=self._select_mandatory_cartesian_indexes, select_cartesian_indexes=self._select_cartesian_indexes, target_rows=target_rows, row_start=row_start, row_count=row_count, identity_fields=identity_fields, foreign_keys=foreign_keys, context=context, fields=fields, mandatory_assignments=mandatory_assignments, unique_parent_assignments=unique_parent_assignments, allocation_plan=allocation_plan)

    def _select_mandatory_cartesian_indexes(self, *, components: list[tuple[tuple[str, ...], list[Any]]], mandatory_assignments: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]], unique_parent_assignments: list[tuple[tuple[str, ...], list[tuple[Any, ...]]]], candidate_count: int, row_start: int, row_count: int, target_rows: int, identity_fields: tuple[str, ...], allocation_plan: dict[str, Any] | None=None) -> list[int]:
        return select_mandatory_cartesian_indexes(seed=self._seed, error_type=EntityGenerationError, permutation_multiplier=self._permutation_multiplier, components=components, mandatory_assignments=mandatory_assignments, unique_parent_assignments=unique_parent_assignments, candidate_count=candidate_count, row_start=row_start, row_count=row_count, target_rows=target_rows, identity_fields=identity_fields, allocation_plan=allocation_plan)

    def _select_cartesian_indexes(
        self,
        *,
        candidate_count: int,
        row_start: int,
        row_count: int,
        target_rows: int,
    ) -> list[int]:
        return select_cartesian_indexes(
            seed=self._seed,
            permutation_multiplier=self._permutation_multiplier,
            candidate_count=candidate_count,
            row_start=row_start,
            row_count=row_count,
            target_rows=target_rows,
        )

    @staticmethod
    def _permutation_multiplier(candidate_count: int) -> int:
        return calculate_permutation_multiplier(candidate_count)

    @staticmethod
    def _local_identity_values(*, field: dict[str, Any], target_rows: int) -> range | list[Any]:
        return local_identity_values(field=field, target_rows=target_rows, error_type=EntityGenerationError)

    @staticmethod
    def _validate_identity_uniqueness(*, entity_name: str, rows: list[dict[str, Any]], identity_fields: tuple[str, ...]) -> None:
        validate_identity_uniqueness(entity_name=entity_name, rows=rows, identity_fields=identity_fields, error_type=EntityGenerationError)
