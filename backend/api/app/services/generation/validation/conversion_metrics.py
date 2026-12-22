"""
File: conversion_metrics.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Aggregates artifact conversion errors across validation metrics.

Responsibilities:
-----------------
- Update identity conversion-error counts.
- Update constraint and domain conversion-error counts.
- Update semantic uniqueness evaluation errors.
"""
from __future__ import annotations

from typing import Any


def aggregate_conversion_metrics(
    *,
    identity_entities: dict[str, Any],
    constraint_metrics: dict[str, Any],
    domain_fields: dict[str, Any],
    semantic_unique_metrics: dict[str, Any],
    conversion_errors: dict[tuple[str, int, str], dict[str, Any]],
    evidence: Any,
    errors: list[str],
) -> None:
    for entity_name, metric in identity_entities.items():
        identity_fields = set(metric.get("identity_fields", []))
        metric["conversion_error_count"] = sum(
            1
            for error_entity, _, error_field in conversion_errors
            if (
                error_entity == entity_name
                and error_field in identity_fields
            )
        )

    for metric in constraint_metrics.values():
        metric["conversion_error_count"] = sum(
            1
            for error_entity, _, error_field in conversion_errors
            if (
                error_entity == metric["entity"]
                and error_field == metric["field"]
            )
        )

    for metric in domain_fields.values():
        artifact_error_count = sum(
            1
            for error_entity, _, error_field in conversion_errors
            if (
                error_entity == metric["entity"]
                and error_field == metric["field"]
            )
        )
        metric["conversion_error_count"] += artifact_error_count

    for metric in semantic_unique_metrics.values():
        metric["conversion_error_count"] = sum(
            1
            for error_entity, _, error_field in conversion_errors
            if (
                error_entity == metric["entity"]
                and error_field == metric["field"]
            )
        )
        if (
            metric["conversion_error_count"]
            and metric["evaluation_error"] is None
        ):
            metric["evaluation_error"] = (
                "One or more artifact values could not be converted "
                "to the declared field type."
            )

    evidence.conversion_errors = list(conversion_errors.values())

    for conversion_error in evidence.conversion_errors:
        errors.append(
            f"{conversion_error['entity']}."
            f"{conversion_error['field']}: invalid "
            f"{conversion_error['field_type']} artifact value "
            f"at row {conversion_error['row_number']}: "
            f"{conversion_error['error']}"
        )
