"""
File: rule_outcomes.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Evaluates non-relationship rule-level conformance outcomes.

Responsibilities:
-----------------
- Evaluate semantic uniqueness and population rules.
- Evaluate identity and constraint rules.
- Evaluate schema and domain rules.
- Evaluate foreign-key integrity outcomes.
"""
from __future__ import annotations

from typing import Any

from app.models.generation_validation_status_model import GenerationValidationStatus


def evaluate_rule_outcomes(
    *,
    semantic_unique_metrics: dict[str, Any],
    completeness_entities: dict[str, Any],
    identity_entities: dict[str, Any],
    constraint_metrics: dict[str, Any],
    schema_entities: dict[str, Any],
    domain_fields: dict[str, Any],
    relationship_metrics: dict[str, Any],
    errors: list[str],
) -> list[dict[str, Any]]:
    rule_results: list[dict[str, Any]] = []

    def record_rule(
        rule_id: str,
        category: str,
        status: GenerationValidationStatus,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        rule_results.append({
            "rule_id": rule_id,
            "category": category,
            "status": status,
            "evaluated": status != GenerationValidationStatus.NOT_EVALUATED,
            "details": details or {},
        })

    for field_id, metric in semantic_unique_metrics.items():
        if metric["duplicate_count"]:
            status = GenerationValidationStatus.FAILED
        elif (
            metric["evaluation_error"]
            or metric["rows_checked"] == 0
            or metric["missing_value_count"]
        ):
            status = GenerationValidationStatus.NOT_EVALUATED
        else:
            status = GenerationValidationStatus.PASSED

        record_rule(
            f"semantic_unique:{field_id}",
            "SEMANTIC_UNIQUENESS",
            status,
            details=metric,
        )

        if status == GenerationValidationStatus.FAILED:
            errors.append(
                f"{field_id}: semantic UNIQUE field contains "
                f"{metric['duplicate_count']} duplicate value(s)."
            )
        elif metric["evaluation_error"]:
            errors.append(
                f"{field_id}: could not evaluate semantic unique "
                f"field: {metric['evaluation_error']}"
            )

    for entity_name, metric in completeness_entities.items():
        record_rule(
            f"population:{entity_name}",
            "POPULATION",
            GenerationValidationStatus.PASSED if metric["complete"] else GenerationValidationStatus.FAILED,
            details=metric,
        )

    for entity_name, metric in identity_entities.items():
        if metric.get("conversion_error_count"):
            status = GenerationValidationStatus.NOT_EVALUATED
        elif metric["rows_checked"] == 0:
            status = GenerationValidationStatus.NOT_EVALUATED
        elif (
            metric["duplicate_count"]
            or metric["missing_field_count"]
            or metric["null_component_count"]
        ):
            status = GenerationValidationStatus.FAILED
        else:
            status = GenerationValidationStatus.PASSED

        record_rule(
            f"identity:{entity_name}",
            "IDENTITY",
            status,
            details=metric,
        )

    for name, metric in constraint_metrics.items():
        if (
            metric["evaluation_error_count"]
            or metric.get("conversion_error_count")
        ):
            status = GenerationValidationStatus.NOT_EVALUATED
        elif metric["violation_count"] or metric["missing_field_count"]:
            status = GenerationValidationStatus.FAILED
        elif metric["rows_checked"] == 0:
            status = GenerationValidationStatus.NOT_EVALUATED
        else:
            status = GenerationValidationStatus.PASSED

        record_rule(
            f"constraint:{name}",
            "CONSTRAINT",
            status,
            details=metric,
        )

    for entity_name, metric in schema_entities.items():
        if metric["rows_checked"] == 0:
            status = GenerationValidationStatus.NOT_EVALUATED
        elif metric["missing_fields"] or metric["unexpected_fields"]:
            status = GenerationValidationStatus.FAILED
        else:
            status = GenerationValidationStatus.PASSED

        record_rule(
            f"schema:{entity_name}",
            "SCHEMA",
            status,
            details=metric,
        )

    for field_id, metric in domain_fields.items():
        if metric["conversion_error_count"]:
            status = GenerationValidationStatus.NOT_EVALUATED
        elif metric["invalid_count"] or metric["missing_count"]:
            status = GenerationValidationStatus.FAILED
        elif metric["rows_checked"] == 0:
            status = GenerationValidationStatus.NOT_EVALUATED
        else:
            status = GenerationValidationStatus.PASSED

        record_rule(
            f"domain:{field_id}",
            "DOMAIN",
            status,
            details=metric,
        )

    for name, metric in relationship_metrics.items():
        if metric["missing_field_count"]:
            status = GenerationValidationStatus.FAILED
        elif metric["invalid_reference_count"]:
            status = GenerationValidationStatus.FAILED
        elif (
            metric["conversion_error_count"]
            or metric["source_rows_checked"] == 0
        ):
            status = GenerationValidationStatus.NOT_EVALUATED
        else:
            status = GenerationValidationStatus.PASSED

        record_rule(
            f"foreign_key:{name}",
            "FOREIGN_KEY",
            status,
            details=metric,
        )

    # Evaluate relationship cardinality through the canonical resolver.
    # FK integrity rules above remain separate.

    return rule_results
