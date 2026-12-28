"""
File: test_validation_finalization.py
Generation Validation Finalization Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verify final conformance status and coverage calculations.

Responsibilities:
-----------------
- Verify fully conformant validation results.
- Verify non-conformant results containing failed rules.
- Verify incomplete results containing unevaluated rules.
- Verify overall validity is independent of conformance status.
"""

from app.interfaces.validation_evidence import ValidationEvidence
from app.models.generation_validation_status_model import (
    GenerationValidationStatus,
)
from app.services.generation.validation.finalization import (
    finalize_validation,
)


def finalize(
    statuses: list[GenerationValidationStatus],
    errors: list[str] | None = None,
):
    rule_results = [
        {
            "rule_id": f"RULE-{index:03d}",
            "category": "TEST",
            "status": status,
            "evaluated": (
                status != GenerationValidationStatus.NOT_EVALUATED
            ),
            "details": {},
        }
        for index, status in enumerate(statuses, start=1)
    ]

    evidence = ValidationEvidence()

    result = finalize_validation(
        evidence=evidence,
        rule_results=rule_results,
        errors=errors if errors is not None else [],
        warnings=[],
        entity_map={"PART": object()},
        generated_rows=10,
        expected_rows=10,
    )

    return result, evidence, rule_results


def test_all_passed_rules_produce_conformant_result():
    result, evidence, rule_results = finalize(
        [
            GenerationValidationStatus.PASSED,
            GenerationValidationStatus.PASSED,
        ]
    )

    assert result.valid is True
    assert evidence.rule_results == rule_results
    assert evidence.coverage == {
        "conformance_rules_reported": 2,
        "conformance_rules_passed": 2,
        "conformance_rules_failed": 0,
        "conformance_rules_not_evaluated": 0,
        "conformance_status": "CONFORMANT",
    }


def test_failed_rule_produces_non_conformant_result():
    result, evidence, _ = finalize(
        [
            GenerationValidationStatus.PASSED,
            GenerationValidationStatus.FAILED,
            GenerationValidationStatus.NOT_EVALUATED,
        ]
    )

    assert result.valid is True
    assert evidence.coverage == {
        "conformance_rules_reported": 3,
        "conformance_rules_passed": 1,
        "conformance_rules_failed": 1,
        "conformance_rules_not_evaluated": 1,
        "conformance_status": "NON_CONFORMANT",
    }


def test_unevaluated_rule_without_failures_produces_incomplete_result():
    result, evidence, _ = finalize(
        [
            GenerationValidationStatus.PASSED,
            GenerationValidationStatus.NOT_EVALUATED,
        ]
    )

    assert result.valid is True
    assert evidence.coverage == {
        "conformance_rules_reported": 2,
        "conformance_rules_passed": 1,
        "conformance_rules_failed": 0,
        "conformance_rules_not_evaluated": 1,
        "conformance_status": "INCOMPLETE",
    }


def test_validation_errors_do_not_change_conformance_status():
    result, evidence, _ = finalize(
        [
            GenerationValidationStatus.PASSED,
            GenerationValidationStatus.PASSED,
        ],
        errors=["A separate validation error."],
    )

    assert result.valid is False
    assert result.error_count == 1
    assert evidence.coverage["conformance_status"] == "CONFORMANT"
    assert evidence.coverage["conformance_rules_failed"] == 0
