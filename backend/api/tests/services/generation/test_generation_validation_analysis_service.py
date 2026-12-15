"""
File: test_generation_validation_analysis_service.py
Generation Validation Analysis Service Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies independent validation using completed generation artifacts.

Responsibilities:
-----------------
- Test validation against the immutable input snapshot.
- Verify validation report persistence and progress callback behavior.
- Check readiness and validation failures do not persist partial reports.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.services.generation_validation_analysis_service import (
    GenerationValidationAnalysisService,
)


def build_service():
    context = SimpleNamespace(
        snapshot=SimpleNamespace(
            specification={
                "generation": {"seed": 42},
                "entities": [{"name": "Part"}],
            }
        )
    )

    readiness = MagicMock()
    readiness.require_ready.return_value = context

    evidence = MagicMock()
    evidence.to_dict.return_value = {
        "completeness": {"Part": {"complete": True}},
        "schema": {},
    }

    result = SimpleNamespace(
        valid=True,
        entity_count=1,
        generated_rows=10,
        expected_rows=10,
        errors=[],
        warnings=["Sample warning"],
        error_count=0,
        evidence=evidence,
    )

    validator = MagicMock()
    validator.validate.return_value = result

    store = MagicMock()

    service = GenerationValidationAnalysisService(
        readiness_service=readiness,
        validator=validator,
        validation_store=store,
    )

    return service, readiness, validator, store, context, result


def test_run_validates_snapshot_and_persists_report():
    service, readiness, validator, store, context, result = build_service()

    report = service.run(
        data_model_id="model-1",
        job_id="job-1",
    )

    readiness.require_ready.assert_called_once_with(
        data_model_id="model-1",
        job_id="job-1",
    )
    validator.validate.assert_called_once_with(
        specification=context.snapshot.specification,
        data_model_id="model-1",
        job_id="job-1",
    )

    assert report == {
        "valid": True,
        "entity_count": 1,
        "generated_rows": 10,
        "expected_rows": 10,
        "errors": [],
        "warnings": ["Sample warning"],
        "error_count": 0,
        "evidence": {
            "completeness": {"Part": {"complete": True}},
            "schema": {},
        },
    }

    store.save.assert_called_once_with(
        data_model_id="model-1",
        job_id="job-1",
        validation=report,
    )


def test_readiness_failure_prevents_validation_and_persistence():
    service, readiness, validator, store, _, _ = build_service()
    readiness.require_ready.side_effect = ValueError("Job is not ready")

    try:
        service.run(data_model_id="model-1", job_id="job-1")
    except ValueError as exc:
        assert str(exc) == "Job is not ready"
    else:
        raise AssertionError("Expected readiness failure")

    validator.validate.assert_not_called()
    store.save.assert_not_called()


def test_validation_failure_does_not_persist_partial_report():
    service, _, validator, store, _, _ = build_service()
    validator.validate.side_effect = RuntimeError("Validation failed")

    try:
        service.run(data_model_id="model-1", job_id="job-1")
    except RuntimeError as exc:
        assert str(exc) == "Validation failed"
    else:
        raise AssertionError("Expected validation failure")

    store.save.assert_not_called()
