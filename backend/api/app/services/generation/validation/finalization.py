"""
File: finalization.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Builds the final generation validation result.

Responsibilities:
-----------------
- Attach conformance rule evidence.
- Calculate conformance status counts.
- Update validation coverage status.
- Construct the public validation result.
"""
from __future__ import annotations

from typing import Any

from app.interfaces.generation_validation_result import (
    GenerationValidationResult,
)
from app.models.generation_validation_status_model import GenerationValidationStatus


def finalize_validation(
    *,
    evidence: Any,
    rule_results: list[dict[str, Any]],
    errors: list[str],
    warnings: list[str],
    entity_map: dict[str, Any],
    generated_rows: int,
    expected_rows: int,
) -> GenerationValidationResult:
    evidence.rule_results = rule_results

    rule_status_counts = {
        status: sum(
            1 for result in rule_results
            if result["status"] == status
        )
        for status in (GenerationValidationStatus.PASSED, GenerationValidationStatus.FAILED, GenerationValidationStatus.NOT_EVALUATED)
    }

    evidence.coverage.update({
        "conformance_rules_reported": len(rule_results),
        "conformance_rules_passed": rule_status_counts[GenerationValidationStatus.PASSED],
        "conformance_rules_failed": rule_status_counts[GenerationValidationStatus.FAILED],
        "conformance_rules_not_evaluated": (
            rule_status_counts[GenerationValidationStatus.NOT_EVALUATED]
        ),
        "conformance_status": (
            "NON_CONFORMANT"
            if rule_status_counts[GenerationValidationStatus.FAILED]
            else (
                "INCOMPLETE"
                if rule_status_counts[GenerationValidationStatus.NOT_EVALUATED]
                else "CONFORMANT"
            )
        ),
    })

    return GenerationValidationResult(
        valid=not errors,
        entity_count=len(entity_map),
        generated_rows=generated_rows,
        expected_rows=expected_rows,
        errors=errors,
        warnings=warnings,
        evidence=evidence,
    )
