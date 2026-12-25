"""foreign_key_participation.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Resolves child participation requirements for foreign keys.

Responsibilities:
-----------------
- Resolve relationship-to-foreign-key mappings.
- Aggregate child participation across declarations.
- Apply mandatory precedence to conflicting declarations.
"""
from __future__ import annotations

from typing import Any

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
)
from app.services.shared.relationships.endpoint import (
    resolve_relationship_mapping,
)


def resolve_foreign_key_child_participation(
    *,
    relationships: list[Any],
    canonical_foreign_keys: Any,
) -> dict[str, str]:
    foreign_key_child_participation: dict[str, str] = {}

    for relationship in relationships:
        resolution = resolve_relationship_mapping(
            relationship,
            canonical_foreign_keys,
        )

        if (
            not resolution.is_mapped
            or resolution.foreign_key is None
            or resolution.direction is None
        ):
            continue

        child_participation = (
            resolution.source_participation
            if resolution.direction == "FORWARD"
            else resolution.target_participation
        )

        fk_name = resolution.foreign_key.name
        existing = foreign_key_child_participation.get(fk_name)

        # Conflicting declarations must fail closed.
        if (
            existing == RELATIONSHIP_PARTICIPATION_MANDATORY
            or child_participation == RELATIONSHIP_PARTICIPATION_MANDATORY
        ):
            foreign_key_child_participation[fk_name] = (
                RELATIONSHIP_PARTICIPATION_MANDATORY
            )
        else:
            foreign_key_child_participation[fk_name] = (
                child_participation
            )

    return foreign_key_child_participation
