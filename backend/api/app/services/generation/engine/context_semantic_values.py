"""Generation Semantic Value Registry

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements semantic-value registries used by the generation runtime context.

Responsibilities:
-----------------
- Store and retrieve regular semantic values.
- Register and retrieve position-aware UNIQUE semantic values.
- Raise context integrity errors for conflicting semantic registrations."""

from __future__ import annotations

from collections.abc import Mapping

from app.services.generation.engine.context_errors import GenerationContextIntegrityError


class SemanticValuesMixin:
    """Manage regular and position-aware UNIQUE semantic values."""

    def get_semantic_values(
        self,
        *,
        entity_name: str,
        field_name: str,
        chunk_number: int | None = None,
    ) -> list[str]:
        """Return semantic values prepared for a field."""

        if chunk_number is None:
            return self.semantic_values_by_field.get(
                (entity_name, field_name),
                [],
            )

        return self.semantic_values_by_chunk.get(
            (entity_name, field_name, chunk_number),
            [],
        )

    def add_semantic_values(
        self,
        *,
        entity_name: str,
        field_name: str,
        values: list[str],
        chunk_number: int | None = None,
    ) -> None:
        """Register semantic values prepared for a field."""

        if chunk_number is None:
            self.semantic_values_by_field[
                (entity_name, field_name)
            ] = list(values)
            return

        self.semantic_values_by_chunk[
            (entity_name, field_name, chunk_number)
        ] = list(values)

    def get_unique_semantic_value(
        self,
        *,
        entity_name: str,
        field_name: str,
        row_index: int,
    ) -> str | None:
        """Return the UNIQUE semantic value assigned to one global row."""

        if (
            isinstance(row_index, bool)
            or not isinstance(row_index, int)
            or row_index < 0
        ):
            raise GenerationContextIntegrityError(
                f"Invalid UNIQUE semantic row position: {row_index!r}."
            )

        values = self.semantic_values_by_row.get((entity_name, field_name))
        if values is None:
            return None

        return values.get(row_index)

    def add_unique_semantic_values(
        self,
        *,
        entity_name: str,
        field_name: str,
        values_by_row: Mapping[int, str],
    ) -> None:
        """Register immutable UNIQUE semantic values at global row positions."""

        key = (entity_name, field_name)

        if not isinstance(values_by_row, Mapping):
            raise GenerationContextIntegrityError(
                "UNIQUE semantic values must be supplied as a row mapping."
            )

        existing = self.semantic_values_by_row.get(key, {})
        incoming: dict[int, str] = {}

        for row_index, value in values_by_row.items():
            if (
                isinstance(row_index, bool)
                or not isinstance(row_index, int)
                or row_index < 0
            ):
                raise GenerationContextIntegrityError(
                    f"Invalid UNIQUE semantic row position: {row_index!r}."
                )

            if not isinstance(value, str) or not value.strip():
                raise GenerationContextIntegrityError(
                    f"Invalid UNIQUE semantic value at row {row_index}."
                )

            previous = existing.get(row_index)
            if previous is not None and previous != value:
                raise GenerationContextIntegrityError(
                    f"Conflicting UNIQUE semantic value for "
                    f"{entity_name}.{field_name} at row {row_index}."
                )

            pending = incoming.get(row_index)
            if pending is not None and pending != value:
                raise GenerationContextIntegrityError(
                    f"Conflicting incoming UNIQUE semantic value at row "
                    f"{row_index}."
                )

            incoming[row_index] = value

        combined = dict(existing)
        combined.update(incoming)

        normalized = [
            value.strip().casefold()
            for value in combined.values()
        ]
        if len(normalized) != len(set(normalized)):
            raise GenerationContextIntegrityError(
                f"Duplicate UNIQUE semantic values for "
                f"{entity_name}.{field_name}."
            )

        if combined != existing:
            self.semantic_values_by_row[key] = combined

    def get_unique_semantic_values(
        self,
        *,
        entity_name: str,
        field_name: str,
    ) -> dict[int, str] | None:
        """Return a defensive copy, or None if no mapping is registered."""

        values = self.semantic_values_by_row.get((entity_name, field_name))
        return None if values is None else dict(values)
