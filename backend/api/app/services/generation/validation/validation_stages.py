"""
File: validation_stages.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates individual generation validation stages.

Responsibilities:
-----------------
- Evaluate identity and primary-key evidence.
- Evaluate constraints and generated schema.
- Evaluate domain and null completeness.
- Evaluate canonical foreign-key integrity.
"""
from __future__ import annotations

from typing import Any, Callable

from app.services.generation.validation.identity import validate_identity
from app.services.generation.validation.constraints import validate_constraints
from app.services.generation.validation.schema import validate_schema
from app.services.generation.validation.domain_validity import validate_domain_fields
from app.services.generation.validation.null_completeness import validate_null_completeness
from app.services.generation.validation.foreign_key_integrity import (
    validate_foreign_key_integrity,
)


def run_validation_stages(
    *,
    entities: list[dict[str, Any]],
    specification: dict[str, Any],
    foreign_keys: list[dict[str, Any]],
    field_types: dict[str, Any],
    data_model_id: str,
    job_id: str,
    conversion_errors: dict[tuple[str, int, str], dict[str, Any]],
    iter_typed_rows: Callable[..., Any],
    convert_value: Callable[..., Any],
    report_progress: Callable[..., None],
    errors: list[str],
    evidence: Any,
) -> tuple[Any, ...]:
    report_progress(
        stage='identity_uniqueness',
        status='PROGRESS',
        message='Checking identity uniqueness',
    )

    identity_entities, primary_key_evidence = validate_identity(
        entities=entities,
        field_types=field_types,
        data_model_id=data_model_id,
        job_id=job_id,
        iter_typed_rows=iter_typed_rows,
        errors=errors,
    )
    evidence.primary_keys = primary_key_evidence

    # ------------------------------------------------------------
    # 3. Constraint validation
    # ------------------------------------------------------------

    report_progress(
        stage='constraint_validation',
        status='PROGRESS',
        message='Evaluating specification constraints',
    )

    constraint_metrics, constraint_evidence = validate_constraints(
        specification=specification,
        field_types=field_types,
        data_model_id=data_model_id,
        job_id=job_id,
        iter_typed_rows=iter_typed_rows,
        convert_value=convert_value,
        errors=errors,
    )
    evidence.constraints = constraint_evidence

    # ------------------------------------------------------------
    # 4. Schema evidence
    # ------------------------------------------------------------

    report_progress(
        stage='schema_evidence',
        status='PROGRESS',
        message='Checking generated schema evidence',
    )

    schema_entities, schema_evidence = validate_schema(
        entities=entities,
        field_types=field_types,
        data_model_id=data_model_id,
        job_id=job_id,
        iter_typed_rows=iter_typed_rows,
        errors=errors,
    )
    evidence.schema = schema_evidence

    # ------------------------------------------------------------
    # 5. Domain validity evidence
    # ------------------------------------------------------------

    report_progress(
        stage='domain_validity',
        status='PROGRESS',
        message='Checking field domain validity',
    )

    domain_fields: dict[str, Any] = {}
    domain_fields = validate_domain_fields(
        entities=entities,
        field_types=field_types,
        data_model_id=data_model_id,
        job_id=job_id,
        conversion_errors=conversion_errors,
        iter_typed_rows=iter_typed_rows,
        convert_value=convert_value,
        errors=errors,
    )

    evidence.domain_validity = {
        "fields_checked": len(domain_fields),
        "fields": domain_fields,
        "rows_checked": sum(
            metric["rows_checked"]
            for metric in domain_fields.values()
        ),
        "invalid_count": sum(
            metric["invalid_count"]
            for metric in domain_fields.values()
        ),
        "missing_count": sum(
            metric["missing_count"]
            for metric in domain_fields.values()
        ),
        "conversion_error_count": sum(
            metric["conversion_error_count"]
            for metric in domain_fields.values()
        ),
    }

    # ------------------------------------------------------------
    # 6. Null completeness evidence
    # ------------------------------------------------------------

    report_progress(
        stage='null_completeness',
        status='PROGRESS',
        message='Measuring null and blank-field completeness',
    )

    evidence.null_completeness = validate_null_completeness(
        entities=entities,
        field_types=field_types,
        data_model_id=data_model_id,
        job_id=job_id,
        iter_typed_rows=iter_typed_rows,
    )

    # ------------------------------------------------------------
    (
        canonical_foreign_keys,
        canonical_foreign_key_error,
        relationships,
        relationship_metrics,
        foreign_key_evidence,
    ) = validate_foreign_key_integrity(
        foreign_keys=foreign_keys,
        specification=specification,
        field_types=field_types,
        conversion_errors=conversion_errors,
        data_model_id=data_model_id,
        job_id=job_id,
        iter_typed_rows=iter_typed_rows,
        report_progress=report_progress,
        errors=errors,
    )

    evidence.foreign_keys = foreign_key_evidence

    return (
        identity_entities,
        constraint_metrics,
        schema_entities,
        domain_fields,
        canonical_foreign_keys,
        canonical_foreign_key_error,
        relationships,
        relationship_metrics,
    )
