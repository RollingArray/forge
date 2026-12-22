"""File: validator.py
Generation Validator

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate generated artifacts against specifications.

Responsibilities:
-----------------
- Validate generated rows and typed values.
- Check constraints, identity, and relationships.
- Produce validation results and evidence.
"""
from __future__ import annotations

from typing import Any, Callable

from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.engine.value_conversion import convert_value

from app.services.generation.validation.semantic_uniqueness import (
    validate_semantic_uniqueness,
)

from app.services.generation.validation.row_access import (
    count_rows,
    iter_typed_rows,
)
from app.services.generation.validation.population import (
    evaluate_population,
)
from app.services.generation.validation.validation_context import (
    build_validation_context,
)
from app.services.generation.validation.progress import (
    create_progress_reporter,
)
from app.services.generation.validation.validation_stages import (
    run_validation_stages,
)
from app.services.generation.validation.coverage import (
    build_coverage_evidence,
)
from app.services.generation.validation.conversion_metrics import (
    aggregate_conversion_metrics,
)
from app.services.generation.validation.rule_outcomes import (
    evaluate_rule_outcomes,
)
from app.services.generation.validation.relationship_conformance import (
    evaluate_relationship_conformance,
)
from app.services.generation.validation.finalization import (
    finalize_validation,
)


class GenerationValidationError(ValueError):
    """Raised when generated data fails production validation."""


from app.interfaces.validation_evidence import ValidationEvidence
from app.interfaces.generation_validation_result import GenerationValidationResult




class GenerationValidator:
    """Validate committed generated artifacts against the specification."""

    def __init__(
        self,
        *,
        artifact_reader: GenerationArtifactReader | None = None,
    ) -> None:
        self._artifact_reader = (
            artifact_reader
            if artifact_reader is not None
            else GenerationArtifactReader()
        )

    def validate(
        self,
        *,
        specification: dict[str, Any],
        data_model_id: str,
        job_id: str,
        progress_callback: Callable[..., None] | None = None,
    ) -> GenerationValidationResult:
        errors: list[str] = []
        warnings: list[str] = []
        evidence = ValidationEvidence()

        entities = specification.get("entities", [])
        foreign_keys = specification.get("foreign_keys", [])

        expected_rows = 0
        generated_rows = 0
        completeness_entities: dict[str, Any] = {}

        entity_map, field_types = build_validation_context(entities)

        conversion_errors: dict[
            tuple[str, int, str], dict[str, Any]
        ] = {}

        report_progress = create_progress_reporter(progress_callback)

        def iter_typed_rows(
            *,
            data_model_id: str,
            job_id: str,
            entity_name: str,
            field_types: dict[str, Any],
        ):
            return self._iter_typed_rows(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
                field_types=field_types,
                conversion_errors=conversion_errors,
            )

        # ------------------------------------------------------------
        # 1. Population counts
        # ------------------------------------------------------------

        expected_rows, generated_rows, completeness_entities = (
            evaluate_population(
                validator=self,
                entities=entities,
                data_model_id=data_model_id,
                job_id=job_id,
                report_progress=report_progress,
                errors=errors,
                evidence=evidence,
            )
        )

        # ------------------------------------------------------------
        # 2. Identity uniqueness
        # ------------------------------------------------------------

        (
            identity_entities,
            constraint_metrics,
            schema_entities,
            domain_fields,
            canonical_foreign_keys,
            canonical_foreign_key_error,
            relationships,
            relationship_metrics,
        ) = run_validation_stages(
            entities=entities,
            specification=specification,
            field_types=field_types,
            data_model_id=data_model_id,
            job_id=job_id,
            conversion_errors=conversion_errors,
            iter_typed_rows=iter_typed_rows,
            report_progress=report_progress,
            errors=errors,
            evidence=evidence,
            convert_value=self._convert_value,
            foreign_keys=foreign_keys,
        )

        # 8. Validation coverage evidence
        # ------------------------------------------------------------

        report_progress(
            stage='validation_coverage',
            status='PROGRESS',
            message='Calculating validation coverage evidence',
        )

        evidence.coverage = build_coverage_evidence(
            entities=entities,
            foreign_keys=foreign_keys,
            specification=specification,
            evidence=evidence,
        )

        # ------------------------------------------------------------
        # 9. Semantic UNIQUE field validation
        # ------------------------------------------------------------

        report_progress(
            stage='semantic_unique',
            status='PROGRESS',
            message='Checking semantic UNIQUE field rules',
        )

        semantic_unique_metrics = validate_semantic_uniqueness(
            entities=entities,
            field_types=field_types,
            data_model_id=data_model_id,
            job_id=job_id,
            iter_typed_rows=iter_typed_rows,
        )

        # Surface conversion failures in evidence and rule metrics.
        aggregate_conversion_metrics(
            identity_entities=identity_entities,
            constraint_metrics=constraint_metrics,
            domain_fields=domain_fields,
            semantic_unique_metrics=semantic_unique_metrics,
            conversion_errors=conversion_errors,
            evidence=evidence,
            errors=errors,
        )

        # ------------------------------------------------------------
        # 10. Rule-level conformance outcomes
        # ------------------------------------------------------------

        report_progress(
            stage='rule_level_conformance',
            status='PROGRESS',
            message='Evaluating rule-level conformance',
        )

        rule_results = evaluate_rule_outcomes(
            semantic_unique_metrics=semantic_unique_metrics,
            completeness_entities=completeness_entities,
            identity_entities=identity_entities,
            constraint_metrics=constraint_metrics,
            schema_entities=schema_entities,
            domain_fields=domain_fields,
            relationship_metrics=relationship_metrics,
            errors=errors,
        )

        rule_results.extend(
            evaluate_relationship_conformance(
                relationships=relationships,
                canonical_foreign_keys=canonical_foreign_keys,
                canonical_foreign_key_error=canonical_foreign_key_error,
                entity_map=entity_map,
                field_types=field_types,
                data_model_id=data_model_id,
                job_id=job_id,
                conversion_errors=conversion_errors,
                iter_typed_rows=iter_typed_rows,
                errors=errors,
            )
        )
        evidence.rule_results = rule_results

        rule_status_counts = {
            status: sum(
                1 for result in rule_results
                if result["status"] == status
            )
            for status in ("PASSED", "FAILED", "NOT_EVALUATED")
        }

        evidence.coverage.update({
            "conformance_rules_reported": len(rule_results),
            "conformance_rules_passed": rule_status_counts["PASSED"],
            "conformance_rules_failed": rule_status_counts["FAILED"],
            "conformance_rules_not_evaluated": (
                rule_status_counts["NOT_EVALUATED"]
            ),
            "conformance_status": (
                "NON_CONFORMANT"
                if rule_status_counts["FAILED"]
                else (
                    "INCOMPLETE"
                    if rule_status_counts["NOT_EVALUATED"]
                    else "CONFORMANT"
                )
            ),
        })

        return finalize_validation(
            evidence=evidence,
            rule_results=rule_results,
            errors=errors,
            warnings=warnings,
            entity_map=entity_map,
            generated_rows=generated_rows,
            expected_rows=expected_rows,
        )

    def _count_rows(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
    ) -> int:
        return count_rows(
            artifact_reader=self._artifact_reader,
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
        )

    def _iter_typed_rows(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        field_types: dict[str, Any],
        conversion_errors: dict[
            tuple[str, int, str], dict[str, Any]
        ] | None = None,
    ):
        return iter_typed_rows(
            artifact_reader=self._artifact_reader,
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
            field_types=field_types,
            conversion_errors=conversion_errors,
            convert=self._convert_value,
        )

    @staticmethod
    def _convert_value(
        value: Any,
        field_type: Any,
    ) -> Any:
        return convert_value(value, field_type)
