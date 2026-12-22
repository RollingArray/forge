"""Foreign-Key Generation

Author:
-------
Ranjoy Sen

Purpose:
--------
Resolves and assigns foreign-key values from generated parent identity key spaces.

Responsibilities:
-----------------
- Resolve foreign-key assignments using the generation context.
- Assign values from available parent key spaces.
- Validate foreign-key resolution and raise dedicated generation errors."""

from __future__ import annotations

import random
from collections.abc import Collection
from typing import Any

from app.services.generation.engine.context import GenerationContext


class ForeignKeyGenerationError(ValueError):
    """Raised when a foreign key cannot be resolved."""


class ForeignKeyGenerator:
    """Resolve foreign keys from generated parent key spaces."""

    def __init__(self, seed: int) -> None:
        self._random = random.Random(seed)

    def assign_from_context(
        self,
        *,
        row: dict[str, Any],
        child_fields: tuple[str, ...],
        parent_entity: str,
        parent_fields: tuple[str, ...],
        context: GenerationContext,
    ) -> None:
        """
        Assign a foreign key using a generated parent key space.

        Composite foreign keys are selected as complete tuples.
        """

        # The ordered view is sufficient for both the empty-space check
        # and deterministic selection. Do not construct a second full set.
        indexed_parent_keys = context.get_indexed_key_space_view(
            entity_name=parent_entity,
            fields=parent_fields,
        )

        self.assign(
            row=row,
            source_fields=child_fields,
            target_fields=parent_fields,
            parent_keys=indexed_parent_keys,
            indexed_parent_keys=indexed_parent_keys,
        )

    def assign(
        self,
        *,
        row: dict[str, Any],
        source_fields: tuple[str, ...],
        target_fields: tuple[str, ...],
        parent_keys: Collection[tuple[Any, ...]],
        indexed_parent_keys: Collection[tuple[Any, ...]] | None = None,
    ) -> None:
        """Assign one foreign-key relationship."""

        if not source_fields:
            raise ForeignKeyGenerationError(
                "Foreign-key source fields cannot be empty."
            )

        if len(source_fields) != len(target_fields):
            raise ForeignKeyGenerationError(
                "Foreign-key source and target field counts differ."
            )

        if not parent_keys:
            raise ForeignKeyGenerationError(
                "Parent key space is empty."
            )

        selection_space = (
            indexed_parent_keys
            if indexed_parent_keys
            else tuple(parent_keys)
        )

        selected_key = self._random.choice(
            selection_space
        )

        for source_field, value in zip(
            source_fields,
            selected_key,
            strict=True,
        ):
            row[source_field] = value
