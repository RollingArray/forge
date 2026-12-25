"""
File: foreign_key_integrity.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates generated foreign-key references and records integrity evidence.

Responsibilities:
-----------------
- Normalize declarations.
- Resolve child participation.
- Validate parent and child keys.
- Collect diagnostics and integrity metrics.
"""
from __future__ import annotations

from typing import Any, Callable

from app.services.generation.validation.foreign_key_participation import (
    resolve_foreign_key_child_participation,
)
from app.services.generation.validation.foreign_key_validation import (
    validate_foreign_key,
)


from app.services.shared.relationships.endpoint import (
    normalize_foreign_key_mappings,
)


def validate_foreign_key_integrity(
    *,
    foreign_keys: list[dict[str, Any]],
    specification: dict[str, Any],
    field_types: dict[str, Any],
    conversion_errors: dict[tuple[str, int, str], dict[str, Any]],
    data_model_id: str,
    job_id: str,
    iter_typed_rows: Callable[..., Any],
    report_progress: Callable[..., None],
    errors: list[str],
) -> tuple[Any, str | None, list[Any], dict[str, Any], dict[str, Any]]:
    # 7. Foreign-key integrity
    # ------------------------------------------------------------

    report_progress(
        stage='foreign_key_integrity',
        status='PROGRESS',
        message='Checking foreign-key integrity',
    )




    try:
        canonical_foreign_keys = normalize_foreign_key_mappings(
            foreign_keys
        )
        canonical_foreign_key_error = None
    except ValueError as exc:
        canonical_foreign_keys = ()
        canonical_foreign_key_error = str(exc)

    relationships = specification.get("relationships", [])
    if not isinstance(relationships, list):
        relationships = []

    foreign_key_child_participation = {}

    if canonical_foreign_key_error is None:
        foreign_key_child_participation = (
            resolve_foreign_key_child_participation(
                relationships=relationships,
                canonical_foreign_keys=canonical_foreign_keys,
            )
        )

    relationship_metrics: dict[str, Any] = {}

    for foreign_key in foreign_keys:
        name = foreign_key["name"]
        relationship_metrics[name] = validate_foreign_key(
            foreign_key=foreign_key,
            field_types=field_types,
            conversion_errors=conversion_errors,
            data_model_id=data_model_id,
            job_id=job_id,
            iter_typed_rows=iter_typed_rows,
            foreign_key_child_participation=(
                foreign_key_child_participation
            ),
            errors=errors,
        )

    foreign_key_evidence = {
        "relationships_checked": len(relationship_metrics),
        "relationships": relationship_metrics,
        "source_rows_checked": sum(
            metric["source_rows_checked"]
            for metric in relationship_metrics.values()
        ),
        "invalid_reference_count": sum(
            metric["invalid_reference_count"]
            for metric in relationship_metrics.values()
        ),
        "missing_field_count": sum(
            metric["missing_field_count"]
            for metric in relationship_metrics.values()
        ),
        "null_reference_count": sum(
            metric["null_reference_count"]
            for metric in relationship_metrics.values()
        ),
        "partial_null_reference_count": sum(
            metric["partial_null_reference_count"]
            for metric in relationship_metrics.values()
        ),
    }

    # ------------------------------------------------------------

    return (
        canonical_foreign_keys,
        canonical_foreign_key_error,
        relationships,
        relationship_metrics,
        foreign_key_evidence,
    )
