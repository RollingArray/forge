"""Entity Row Generator

Author:
-------
Ranjoy Sen

Purpose:
--------
Builds entity rows using FORGE scalar-field and foreign-key generation semantics.

Responsibilities:
-----------------
- Generate scalar field values from field specifications.
- Assign foreign-key values using the generation context.
- Assemble one generated row for the requested entity.
- Raise dedicated errors when row generation cannot be completed."""

from __future__ import annotations

from typing import Any

from app.constants.specification_vocabulary import (
    SEMANTIC_MODE_UNIQUE,
    SEMANTIC_MODE_VOCABULARY,
    STRING_GENERATOR_SEMANTIC,
)

from app.services.generation.engine.context import GenerationContext
from app.services.generation.engine.foreign_keys import ForeignKeyGenerator
from app.services.generation.engine.generator import Generator


class RowGenerationError(ValueError):
    """Raised when a row cannot be generated."""


class RowGenerator:
    """Generate one entity row using production generation semantics."""

    def __init__(
        self,
        *,
        seed: int,
    ) -> None:
        self._generator = Generator(seed=seed)
        self._foreign_keys = ForeignKeyGenerator(seed=seed)

    def generate_row(
        self,
        *,
        entity_name: str,
        fields: list[dict[str, Any]],
        foreign_keys: list[dict[str, Any]],
        context: GenerationContext,
        row_number: int,
        chunk_number: int | None = None,
        initial_values: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Generate one row.

        Composite foreign keys have precedence over independent
        single-field foreign keys. Scalar generation only fills
        fields that have not already been assigned.
        """

        expected_fieldnames = [
            field["name"]
            for field in fields
        ]

        if len(expected_fieldnames) != len(set(expected_fieldnames)):
            raise RowGenerationError(
                f"Duplicate field names in specification for "
                f"entity {entity_name!r}."
            )

        expected_fieldname_set = set(expected_fieldnames)

        row: dict[str, Any] = dict(initial_values or {})

        composite_foreign_keys = [
            foreign_key
            for foreign_key in foreign_keys
            if len(foreign_key["child_fields"]) > 1
        ]

        single_foreign_keys = [
            foreign_key
            for foreign_key in foreign_keys
            if len(foreign_key["child_fields"]) == 1
        ]

        for foreign_key in composite_foreign_keys:
            if all(
                field in row
                for field in foreign_key["child_fields"]
            ):
                continue

            self._assign_foreign_key(
                row=row,
                foreign_key=foreign_key,
                context=context,
            )

        for foreign_key in single_foreign_keys:
            source_field = foreign_key["child_fields"][0]

            if source_field in row:
                continue

            self._assign_foreign_key(
                row=row,
                foreign_key=foreign_key,
                context=context,
            )

        for field in fields:
            field_name = field["name"]

            if field_name in row:
                continue

            generation = field.get("generation") or {}

            if generation.get("generator") == STRING_GENERATOR_SEMANTIC:
                parameters = generation.get("parameters") or {}
                mode = str(parameters.get("mode", "")).strip().upper()

                if mode == SEMANTIC_MODE_UNIQUE:
                    row_index = row_number - 1
                    semantic_value = context.get_unique_semantic_value(
                        entity_name=entity_name,
                        field_name=field_name,
                        row_index=row_index,
                    )

                    if semantic_value is None:
                        raise RowGenerationError(
                            f"No valid row-indexed UNIQUE semantic value "
                            f"available for {entity_name}.{field_name} "
                            f"at global row index {row_index}."
                        )

                    if not isinstance(semantic_value, str) or not semantic_value.strip():
                        raise RowGenerationError(
                            f"Semantic value missing or invalid for "
                            f"{entity_name}.{field_name} "
                            f"at global row index {row_index}."
                        )

                    row[field_name] = semantic_value
                    continue

                if mode == SEMANTIC_MODE_VOCABULARY:
                    semantic_values = context.get_semantic_values(
                        entity_name=entity_name,
                        field_name=field_name,
                    )

                    if not semantic_values:
                        raise RowGenerationError(
                            f"No semantic values available for "
                            f"{entity_name}.{field_name}."
                        )

                    row[field_name] = self._generator.choose_from(
                        semantic_values
                    )
                    continue

            row[field_name] = self._generator.generate_value(
                field=field,
                row_number=row_number,
            )

        actual_fieldname_set = set(row)

        missing_fields = [
            name
            for name in expected_fieldnames
            if name not in actual_fieldname_set
        ]

        unexpected_fields = [
            name
            for name in row
            if name not in expected_fieldname_set
        ]

        if missing_fields or unexpected_fields:
            raise RowGenerationError(
                f"Generated row schema mismatch for {entity_name!r}: "
                f"missing fields={missing_fields}, "
                f"unexpected fields={unexpected_fields}."
            )

        return {
            field_name: row[field_name]
            for field_name in expected_fieldnames
        }

    def _assign_foreign_key(
        self,
        *,
        row: dict[str, Any],
        foreign_key: dict[str, Any],
        context: GenerationContext,
    ) -> None:
        child_fields = tuple(
            foreign_key["child_fields"]
        )
        parent_entity = foreign_key["parent_entity"]
        parent_fields = tuple(
            foreign_key["parent_fields"]
        )

        self._foreign_keys.assign_from_context(
            row=row,
            child_fields=child_fields,
            parent_entity=parent_entity,
            parent_fields=parent_fields,
            context=context,
        )
