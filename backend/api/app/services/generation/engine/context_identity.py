"""Generation Identity Key-Space Registry

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements identity key-space operations used by the generation runtime context.

Responsibilities:
-----------------
- Register identity values against generated row positions.
- Restore identity key spaces during generation recovery.
- Validate identity keys and expose indexed key-space views."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.services.generation.engine.context_errors import GenerationContextIntegrityError


class IdentityKeySpaceMixin:
    """Manage validated, position-aware identity key spaces."""

    def add_rows(
        self,
        *,
        entity_name: str,
        rows: list[dict[str, Any]],
        identity_fields: tuple[str, ...],
        row_start: int,
    ) -> None:
        """Register generated identity keys at their global row positions."""

        if isinstance(row_start, bool) or not isinstance(row_start, int):
            raise GenerationContextIntegrityError(
                "Identity row_start must be a non-negative integer."
            )

        if row_start < 0:
            raise GenerationContextIntegrityError(
                "Identity row_start must be a non-negative integer."
            )

        if not identity_fields or not rows:
            return

        incoming = {
            row_start + offset: self._identity_key(
                row=row,
                identity_fields=identity_fields,
            )
            for offset, row in enumerate(rows)
        }

        self._register_identity_rows(
            entity_name=entity_name,
            identity_fields=identity_fields,
            incoming=incoming,
        )

    def _register_identity_rows(
        self,
        *,
        entity_name: str,
        identity_fields: tuple[str, ...],
        incoming: Mapping[int, tuple[Any, ...]],
    ) -> None:
        """Validate a complete registration before mutating context state."""

        entity_positions = self.identity_keys_by_row.get(entity_name, {})
        existing_positions = entity_positions.get(identity_fields, {})

        entity_reverse = self.identity_row_by_key.get(entity_name, {})
        existing_reverse = entity_reverse.get(identity_fields, {})

        pending_positions: dict[int, tuple[Any, ...]] = {}
        pending_reverse: dict[tuple[Any, ...], int] = {}

        for row_index, key in incoming.items():
            try:
                hash(key)
            except TypeError as exc:
                raise GenerationContextIntegrityError(
                    f"Identity key at row {row_index} is not hashable."
                ) from exc

            existing_key = existing_positions.get(row_index)
            if existing_key is not None:
                if existing_key != key:
                    raise GenerationContextIntegrityError(
                        f"Conflicting identity at row {row_index} for "
                        f"{entity_name}{identity_fields}: "
                        f"{existing_key!r} versus {key!r}."
                    )
                continue

            pending_key = pending_positions.get(row_index)
            if pending_key is not None and pending_key != key:
                raise GenerationContextIntegrityError(
                    f"Conflicting identity registrations at row {row_index}."
                )

            existing_row = existing_reverse.get(key)
            if existing_row is not None and existing_row != row_index:
                raise GenerationContextIntegrityError(
                    f"Duplicate identity {key!r} for {entity_name}"
                    f"{identity_fields} at rows {existing_row} and {row_index}."
                )

            pending_row = pending_reverse.get(key)
            if pending_row is not None and pending_row != row_index:
                raise GenerationContextIntegrityError(
                    f"Duplicate identity {key!r} in incoming rows "
                    f"{pending_row} and {row_index}."
                )

            pending_positions[row_index] = key
            pending_reverse[key] = row_index

        if not pending_positions:
            return

        self.identity_keys_by_row.setdefault(
            entity_name,
            {},
        ).setdefault(
            identity_fields,
            {},
        ).update(pending_positions)

        self.identity_row_by_key.setdefault(
            entity_name,
            {},
        ).setdefault(
            identity_fields,
            {},
        ).update(pending_reverse)

        # Invalidate only after a successful registration that adds new rows.
        # Idempotent registrations and rejected registrations leave the cache
        # untouched.
        self._indexed_key_space_cache.pop(
            (entity_name, identity_fields),
            None,
        )

    def restore_key_space(
        self,
        *,
        entity_name: str,
        identity_fields: tuple[str, ...],
        key_space: Mapping[int, tuple[Any, ...]] | Sequence[tuple[Any, ...]],
    ) -> None:
        """Restore identity keys with explicit or contiguous global positions.

        A mapping preserves sparse global row positions. An ordered sequence
        is interpreted as a contiguous range beginning at row zero.
        Unordered sets are deliberately rejected because they carry no
        reliable row-position information.
        """

        if not identity_fields:
            return

        if isinstance(key_space, Mapping):
            incoming = dict(key_space)
        elif (
            isinstance(key_space, Sequence)
            and not isinstance(key_space, (str, bytes, bytearray))
        ):
            incoming = {
                row_index: key
                for row_index, key in enumerate(key_space)
            }
        else:
            raise GenerationContextIntegrityError(
                "Identity key restoration requires a row-position mapping "
                "or an ordered sequence."
            )

        normalized: dict[int, tuple[Any, ...]] = {}

        for row_index, key in incoming.items():
            if (
                isinstance(row_index, bool)
                or not isinstance(row_index, int)
                or row_index < 0
            ):
                raise GenerationContextIntegrityError(
                    f"Invalid identity row position: {row_index!r}."
                )

            if not isinstance(key, tuple):
                raise GenerationContextIntegrityError(
                    f"Identity key at row {row_index} must be a tuple."
                )

            if len(key) != len(identity_fields):
                raise GenerationContextIntegrityError(
                    f"Identity key at row {row_index} has {len(key)} "
                    f"values; expected {len(identity_fields)}."
                )

            normalized[row_index] = key

        self._register_identity_rows(
            entity_name=entity_name,
            identity_fields=identity_fields,
            incoming=normalized,
        )

    @staticmethod
    def _identity_key(
        *,
        row: dict[str, Any],
        identity_fields: tuple[str, ...],
    ) -> tuple[Any, ...]:
        try:
            return tuple(row[field] for field in identity_fields)
        except KeyError as exc:
            raise GenerationContextIntegrityError(
                f"Generated row is missing identity field {exc.args[0]!r}."
            ) from exc

    def get_identity_keys_by_row(
        self,
        *,
        entity_name: str,
        fields: tuple[str, ...],
    ) -> dict[int, tuple[Any, ...]]:
        """Return identity keys mapped to their original global row positions."""

        positions = self.identity_keys_by_row.get(
            entity_name,
            {},
        ).get(
            fields,
            {},
        )

        return dict(positions)

    def get_key_space(
        self,
        *,
        entity_name: str,
        fields: tuple[str, ...],
    ) -> set[tuple[Any, ...]]:
        """Return the generated identity key space for an entity."""

        positions = self.identity_keys_by_row.get(
            entity_name,
            {},
        ).get(
            fields,
            {},
        )

        return set(positions.values())

    def get_indexed_key_space_view(
        self,
        *,
        entity_name: str,
        fields: tuple[str, ...],
    ) -> tuple[tuple[Any, ...], ...]:
        """Return a cached immutable key sequence ordered by global row position."""

        cache_key = (entity_name, fields)
        cached = self._indexed_key_space_cache.get(cache_key)

        if cached is not None:
            return cached

        positions = self.identity_keys_by_row.get(
            entity_name,
            {},
        ).get(
            fields,
            {},
        )

        indexed_keys = tuple(
            positions[row_index]
            for row_index in sorted(positions)
        )

        self._indexed_key_space_cache[cache_key] = indexed_keys
        return indexed_keys

    def get_indexed_key_space(
        self,
        *,
        entity_name: str,
        fields: tuple[str, ...],
    ) -> list[tuple[Any, ...]]:
        """Return a list of identity keys ordered by global row position."""

        return list(
            self.get_indexed_key_space_view(
                entity_name=entity_name,
                fields=fields,
            )
        )
