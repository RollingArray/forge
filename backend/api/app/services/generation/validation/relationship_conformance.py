"""
File: relationship_conformance.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates relationship conformance evaluation.

Responsibilities:
-----------------
- Evaluate relationships in specification order.
- Collect relationship rule outcomes.
- Surface cardinality failures as validation errors.
- Return ordered relationship conformance results.
"""
from __future__ import annotations

from typing import Any, Callable

from app.models.generation_validation_status_model import GenerationValidationStatus
from app.services.generation.validation.relationship_evaluation import (
    evaluate_relationship,
)


def evaluate_relationship_conformance(
    *,
    relationships: list[Any],
    canonical_foreign_keys: list[Any],
    canonical_foreign_key_error: str | None,
    entity_map: dict[str, Any],
    field_types: dict[str, Any],
    data_model_id: str,
    job_id: str,
    conversion_errors: dict[tuple[str, int, str], dict[str, Any]],
    iter_typed_rows: Callable[..., Any],
    errors: list[str],
) -> list[dict[str, Any]]:
    rule_results: list[dict[str, Any]] = []

    for index, relationship in enumerate(relationships, start=1):
        rule_results.append(
            evaluate_relationship(
                index=index,
                relationship=relationship,
                canonical_foreign_keys=canonical_foreign_keys,
                canonical_foreign_key_error=canonical_foreign_key_error,
                entity_map=entity_map,
                field_types=field_types,
                data_model_id=data_model_id,
                job_id=job_id,
                conversion_errors=conversion_errors,
                iter_typed_rows=iter_typed_rows,
            )
        )

    for result in rule_results:
        if (
            result["status"] != GenerationValidationStatus.FAILED
            or result["category"] != "RELATIONSHIP_CARDINALITY"
        ):
            continue

        details = result.get("details") or {}
        reasons = details.get("reasons") or [
            details.get("reason", "Relationship cardinality failed.")
        ]

        errors.append(
            f"Relationship conformance failed "
            f"[{result['rule_id']}]: {'; '.join(reasons)}"
        )

    return rule_results
