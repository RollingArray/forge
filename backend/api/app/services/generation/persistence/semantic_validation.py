"""File: semantic_validation.py

SemanticValidationMixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate persisted semantic values and document structures.

Responsibilities:
-----------------
- Normalize semantic values consistently.
- Validate vocabulary values and row indices.
- Validate persisted UNIQUE value mappings.
- Validate complete semantic document structures.
"""

from __future__ import annotations

from ._semantic_support import *


class SemanticValidationMixin:
    @staticmethod
    def _normalized(value: str) -> str:
        return value.strip().casefold()

    @classmethod
    def _validate_values(
        cls,
        *,
        key: str,
        values: Any,
    ) -> list[str]:
        if not isinstance(values, list):
            raise SemanticStoreIntegrityError(
                f"Semantic values must be a list for {key!r}."
            )

        if not all(
            isinstance(value, str) and value.strip()
            for value in values
        ):
            raise SemanticStoreIntegrityError(
                f"Semantic values must be non-empty strings for {key!r}."
            )

        normalized = [cls._normalized(value) for value in values]
        if len(normalized) != len(set(normalized)):
            raise SemanticStoreIntegrityError(
                f"Duplicate semantic values detected for {key!r}."
            )

        return values

    @classmethod
    def _parse_row_index(cls, row_key: Any, key: str) -> int:
        maximum = str(cls.MAX_GLOBAL_ROW_INDEX)

        if (
            not isinstance(row_key, str)
            or not row_key.isascii()
            or not row_key.isdigit()
            or (len(row_key) > 1 and row_key.startswith("0"))
            or len(row_key) > len(maximum)
            or (
                len(row_key) == len(maximum)
                and row_key > maximum
            )
        ):
            raise SemanticStoreIntegrityError(
                f"Invalid row index {row_key!r} for {key!r}."
            )

        return int(row_key)

    @classmethod
    def _validate_unique_mapping(
        cls,
        *,
        key: str,
        values_by_row: Any,
    ) -> dict[str, str]:
        if not isinstance(values_by_row, dict):
            raise SemanticStoreIntegrityError(
                f"UNIQUE semantic row mapping is invalid for {key!r}."
            )

        normalized_values: set[str] = set()
        validated: dict[str, str] = {}

        for row_key, value in values_by_row.items():
            cls._parse_row_index(row_key, key)

            if not isinstance(value, str) or not value.strip():
                raise SemanticStoreIntegrityError(
                    f"Invalid UNIQUE semantic value at row "
                    f"{row_key!r} for {key!r}."
                )

            normalized = cls._normalized(value)
            if normalized in normalized_values:
                raise SemanticStoreIntegrityError(
                    f"Persisted UNIQUE semantic values contain "
                    f"duplicates for {key!r}."
                )

            normalized_values.add(normalized)
            validated[row_key] = value

        return validated

    @classmethod
    def _validate_document(
        cls,
        document: Any,
        *,
        data_model_id: str,
        job_id: str,
    ) -> dict[str, Any]:
        if not isinstance(document, dict):
            raise SemanticStoreIntegrityError(
                f"Semantic state for job {job_id!r} must be a JSON object."
            )

        if document.get("schema_version") != cls.SCHEMA_VERSION:
            raise SemanticStoreIntegrityError(
                f"Semantic state for job {job_id!r} has unsupported or "
                "missing schema version."
            )

        expected_keys = {
            "schema_version",
            "data_model_id",
            "job_id",
            "fields",
        }
        if set(document) != expected_keys:
            raise SemanticStoreIntegrityError(
                f"Semantic document structure is invalid for job {job_id!r}."
            )

        if document.get("data_model_id") != data_model_id:
            raise SemanticStoreIntegrityError(
                "Semantic state data model ID does not match the "
                f"requested data model {data_model_id!r}."
            )

        if document.get("job_id") != job_id:
            raise SemanticStoreIntegrityError(
                f"Semantic state job ID does not match requested job "
                f"{job_id!r}."
            )

        fields = document.get("fields")
        if not isinstance(fields, dict):
            raise SemanticStoreIntegrityError(
                f"Semantic state fields are invalid for job {job_id!r}."
            )

        for field_key, record in fields.items():
            if not isinstance(field_key, str) or not field_key.strip():
                raise SemanticStoreIntegrityError(
                    "Semantic state contains an invalid field key."
                )

            if not isinstance(record, dict):
                raise SemanticStoreIntegrityError(
                    f"Semantic state record {field_key!r} is invalid."
                )

            entity_name = record.get("entity_name")
            field_name = record.get("field_name")
            mode = record.get("mode")

            if (
                not isinstance(entity_name, str)
                or not entity_name.strip()
                or not isinstance(field_name, str)
                or not field_name.strip()
                or field_key != f"{entity_name}.{field_name}"
            ):
                raise SemanticStoreIntegrityError(
                    f"Semantic field identity is invalid for {field_key!r}."
                )

            if (
                not isinstance(mode, str)
                or mode not in cls.SUPPORTED_MODES
            ):
                raise SemanticStoreIntegrityError(
                    f"Semantic state mode is invalid for {field_key!r}."
                )

            if mode == SEMANTIC_MODE_UNIQUE:
                if set(record) != {
                    "entity_name",
                    "field_name",
                    "mode",
                    "values_by_row",
                }:
                    raise SemanticStoreIntegrityError(
                        f"UNIQUE semantic record structure is invalid "
                        f"for {field_key!r}."
                    )

                cls._validate_unique_mapping(
                    key=field_key,
                    values_by_row=record["values_by_row"],
                )
            else:
                if set(record) != {
                    "entity_name",
                    "field_name",
                    "mode",
                    "values",
                }:
                    raise SemanticStoreIntegrityError(
                        f"VOCABULARY semantic record structure is invalid "
                        f"for {field_key!r}."
                    )

                cls._validate_values(
                    key=field_key,
                    values=record["values"],
                )

        return document
