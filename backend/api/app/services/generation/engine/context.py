"""Generation Runtime Context

Author:
-------
Ranjoy Sen

Purpose:
--------
Maintains shared runtime state and identity registries for a FORGE generation run.

Responsibilities:
-----------------
- Hold generated entity data and position-aware key spaces.
- Compose identity and semantic-value registry behavior through focused mixins.
- Expose generated rows to the generation pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.services.generation.engine.context_errors import GenerationContextIntegrityError
from app.services.generation.engine.context_identity import IdentityKeySpaceMixin
from app.services.generation.engine.context_semantic_values import SemanticValuesMixin




@dataclass
class GenerationContext(SemanticValuesMixin, IdentityKeySpaceMixin):
    """Hold generated data and position-aware key spaces during one generation run."""

    rows_by_entity: dict[str, list[dict[str, Any]]] = field(
        default_factory=dict,
    )

    # Authoritative identity representation:
    # entity -> identity fields -> zero-based global row position -> identity key.
    identity_keys_by_row: dict[
        str,
        dict[tuple[str, ...], dict[int, tuple[Any, ...]]],
    ] = field(default_factory=dict)

    # Reverse index used to detect duplicate identities efficiently.
    identity_row_by_key: dict[
        str,
        dict[tuple[str, ...], dict[tuple[Any, ...], int]],
    ] = field(default_factory=dict)

    semantic_values_by_field: dict[
        tuple[str, str],
        list[str],
    ] = field(default_factory=dict)

    semantic_values_by_chunk: dict[
        tuple[str, str, int],
        list[str],
    ] = field(default_factory=dict)

    # Authoritative UNIQUE semantic representation:
    # (entity, field) -> zero-based global row position -> value.
    semantic_values_by_row: dict[
        tuple[str, str],
        dict[int, str],
    ] = field(default_factory=dict)

    # Cached immutable ordered identity snapshots.
    # The authoritative data remains identity_keys_by_row.
    _indexed_key_space_cache: dict[
        tuple[str, tuple[str, ...]],
        tuple[tuple[Any, ...], ...],
    ] = field(default_factory=dict, repr=False)














    def get_rows(
        self,
        *,
        entity_name: str,
    ) -> list[dict[str, Any]]:
        """Return generated rows for an entity."""

        return self.rows_by_entity.get(
            entity_name,
            [],
        )
