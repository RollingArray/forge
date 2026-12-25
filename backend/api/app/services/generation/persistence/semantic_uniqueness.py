"""File: semantic_uniqueness.py

SemanticUniquenessMixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Manage durable position-aware unique semantic values.

Responsibilities:
-----------------
- Retrieve values by global row position.
- Validate incoming unique semantic assignments.
- Preserve immutable existing row assignments.
- Commit unique values atomically and idempotently.
"""

from __future__ import annotations

from ._semantic_support import *


class SemanticUniquenessMixin:
    def get_unique_values(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        field_name: str,
    ) -> dict[int, str]:
        """Return UNIQUE values keyed by zero-based global row index."""

        record = self.get(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
            field_name=field_name,
        )

        if record is None:
            return {}

        if record["mode"] != SEMANTIC_MODE_UNIQUE:
            raise SemanticStoreIntegrityError(
                f"Semantic field {entity_name}.{field_name} is not UNIQUE."
            )

        return {
            int(row_index): value
            for row_index, value in record["values_by_row"].items()
        }

    def commit_unique_values(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        field_name: str,
        values_by_row: Mapping[int, str],
    ) -> None:
        """Atomically commit UNIQUE values at explicit global row indices.

        Existing row assignments are immutable. Repeating an identical
        assignment is idempotent. Missing row indices remain missing.
        """

        key = self._field_key(entity_name, field_name)

        if not isinstance(values_by_row, Mapping):
            raise SemanticStoreIntegrityError(
                f"UNIQUE semantic values must be a row mapping for {key!r}."
            )

        incoming: dict[int, str] = {}
        incoming_normalized: set[str] = set()

        for row_index, value in values_by_row.items():
            if (
                isinstance(row_index, bool)
                or not isinstance(row_index, int)
                or row_index < 0
                or row_index > self.MAX_GLOBAL_ROW_INDEX
            ):
                raise SemanticStoreIntegrityError(
                    f"Invalid global row index {row_index!r} for {key!r}."
                )

            if not isinstance(value, str) or not value.strip():
                raise SemanticStoreIntegrityError(
                    f"UNIQUE semantic values must be non-empty strings "
                    f"for {key!r}."
                )

            normalized = self._normalized(value)
            if normalized in incoming_normalized:
                raise SemanticStoreIntegrityError(
                    f"Duplicate UNIQUE semantic values detected "
                    f"for {key!r}."
                )

            incoming_normalized.add(normalized)
            incoming[row_index] = value

        if not incoming:
            return

        path = self._semantic_path(data_model_id, job_id)
        path.parent.mkdir(parents=True, exist_ok=True)

        with generation_file_lock(path):
            document = self._read_document(
                path,
                data_model_id=data_model_id,
                job_id=job_id,
            )
            if document is None:
                document = self._empty_document(data_model_id, job_id)

            fields = dict(document["fields"])
            current = fields.get(key)

            if current is not None and current["mode"] != SEMANTIC_MODE_UNIQUE:
                raise SemanticStoreIntegrityError(
                    f"Cannot commit UNIQUE values to semantic field "
                    f"{key!r} with mode {current['mode']!r}."
                )

            current_values: dict[int, str] = {}
            if current is not None:
                current_values = {
                    int(row_index): value
                    for row_index, value in current["values_by_row"].items()
                }

            # Existing row assignments cannot be changed.
            for row_index, value in incoming.items():
                existing_value = current_values.get(row_index)
                if existing_value is not None and existing_value != value:
                    raise SemanticStoreIntegrityError(
                        f"Conflicting UNIQUE semantic value for {key!r} "
                        f"at global row index {row_index}."
                    )

            combined = dict(current_values)
            combined.update(incoming)

            # Enforce uniqueness across all populated row positions.
            normalized_values = [
                self._normalized(value)
                for value in combined.values()
            ]
            if len(normalized_values) != len(set(normalized_values)):
                raise SemanticStoreIntegrityError(
                    f"Duplicate UNIQUE semantic values detected "
                    f"across row positions for {key!r}."
                )

            if combined == current_values:
                return

            fields[key] = {
                "entity_name": entity_name,
                "field_name": field_name,
                "mode": SEMANTIC_MODE_UNIQUE,
                "values_by_row": {
                    str(row_index): value
                    for row_index, value in sorted(combined.items())
                },
            }

            updated = {
                **document,
                "fields": fields,
            }

            self._write_document(
                path,
                updated,
                data_model_id=data_model_id,
                job_id=job_id,
            )
