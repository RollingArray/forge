"""
File: identity.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates generated entity identity uniqueness and primary-key evidence.

Responsibilities:
-----------------
- Scan typed rows for identity fields.
- Detect missing and blank identity components.
- Detect duplicate entity identities.
- Produce primary-key metrics and evidence.
"""
from __future__ import annotations

from typing import Any, Callable


def validate_identity(
    *,
    entities: list[dict[str, Any]],
    field_types: dict[str, Any],
    data_model_id: str,
    job_id: str,
    iter_typed_rows: Callable[..., Any],
    errors: list[str],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate entity identities and aggregate primary-key evidence."""
    identity_entities: dict[str, Any] = {}

    for entity in entities:
        entity_name = entity["name"]
        identity_fields = (
            entity.get("identity") or {}
        ).get("fields", [])

        if not identity_fields:
            continue

        seen: set[tuple[Any, ...]] = set()
        duplicate_count = 0
        missing_field_count = 0
        null_component_count = 0
        rows_checked = 0

        for row_number, row in enumerate(
            iter_typed_rows(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
                field_types=field_types[entity_name],
            ),
            start=1,
        ):
            rows_checked += 1

            try:
                identity = tuple(
                    row[field]
                    for field in identity_fields
                )
            except KeyError as exc:
                missing_field_count += 1
                errors.append(
                    f"{entity_name}: identity field "
                    f"{exc.args[0]!r} missing at row "
                    f"{row_number}."
                )
                continue

            null_component_count += sum(
                1
                for value in identity
                if value is None
                or (
                    isinstance(value, str)
                    and not value.strip()
                )
            )

            if any(
                value is None
                or (
                    isinstance(value, str)
                    and not value.strip()
                )
                for value in identity
            ):
                errors.append(
                    f"{entity_name}: identity contains a null or "
                    f"blank component at row {row_number}."
                )
                continue

            if identity in seen:
                duplicate_count += 1
                errors.append(
                    f"{entity_name}: duplicate identity "
                    f"{identity!r} at row {row_number}."
                )
            else:
                seen.add(identity)

        identity_entities[entity_name] = {
            "rows_checked": rows_checked,
            "unique_identities": len(seen),
            "duplicate_count": duplicate_count,
            "missing_field_count": missing_field_count,
            "null_component_count": null_component_count,
            "identity_fields": list(identity_fields),
        }

    primary_key_evidence = {
        "entities_checked": len(identity_entities),
        "entities": identity_entities,
        "rows_checked": sum(
            metric["rows_checked"]
            for metric in identity_entities.values()
        ),
        "duplicate_count": sum(
            metric["duplicate_count"]
            for metric in identity_entities.values()
        ),
        "missing_field_count": sum(
            metric["missing_field_count"]
            for metric in identity_entities.values()
        ),
        "null_component_count": sum(
            metric["null_component_count"]
            for metric in identity_entities.values()
        ),
    }

    return identity_entities, primary_key_evidence
