"""
File: generation_validation_analysis_service.py
Generation Validation Analysis Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Runs and persists dataset validation independently after generation has completed.

Responsibilities:
-----------------
- Require a completed job with verified artifacts and an immutable input snapshot.
- Validate generated artifacts against the snapshot specification.
- Persist the validation report separately from generation execution.
"""

from typing import Any, Callable

from app.services.generation.validation.validator import GenerationValidator
from app.services.generation.analysis.readiness_service import (
    GenerationAnalysisReadinessService,
)
from app.services.generation.persistence.validation_store import GenerationValidationStore


class GenerationValidationAnalysisService:
    """Run and persist validation independently of generation execution."""

    def __init__(
        self,
        *,
        readiness_service: GenerationAnalysisReadinessService | None = None,
        validator: GenerationValidator | None = None,
        validation_store: GenerationValidationStore | None = None,
    ) -> None:
        self._readiness_service = (
            readiness_service or GenerationAnalysisReadinessService()
        )
        self._validator = validator or GenerationValidator()
        self._validation_store = (
            validation_store or GenerationValidationStore()
        )

    def run(
        self,
        *,
        data_model_id: str,
        job_id: str,
        progress_callback: Callable[..., None] | None = None,
    ) -> dict[str, Any]:
        """Validate a completed job using its immutable input snapshot."""

        context = self._readiness_service.require_ready(
            data_model_id=data_model_id,
            job_id=job_id,
        )

        validation_args = {
            "specification": context.snapshot.specification,
            "data_model_id": data_model_id,
            "job_id": job_id,
        }
        if progress_callback is None:
            result = self._validator.validate(**validation_args)
        else:
            result = self._validator.validate(
                **validation_args,
                progress_callback=progress_callback,
            )

        report = {
            "valid": result.valid,
            "entity_count": result.entity_count,
            "generated_rows": result.generated_rows,
            "expected_rows": result.expected_rows,
            "errors": result.errors,
            "warnings": result.warnings,
            "error_count": result.error_count,
            "evidence": result.evidence.to_dict(),
        }

        self._validation_store.save(
            data_model_id=data_model_id,
            job_id=job_id,
            validation=report,
        )

        return report
