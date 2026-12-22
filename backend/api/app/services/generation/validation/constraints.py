"""
File: constraints.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates specification constraints against generated artifact rows.

Responsibilities:
-----------------
- Evaluate supported comparison operators.
- Convert expected values to declared field types.
- Scan generated rows for constraint violations.
- Produce constraint metrics and evidence.
"""
from __future__ import annotations

from typing import Any, Callable


def validate_constraints(
    *,
    specification: dict[str, Any],
    field_types: dict[str, Any],
    data_model_id: str,
    job_id: str,
    iter_typed_rows: Callable[..., Any],
    convert_value: Callable[[Any, Any], Any],
    errors: list[str],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Evaluate constraints and return metrics with evidence."""
    operators = {
        ">": lambda actual, expected: actual > expected,
        ">=": lambda actual, expected: actual >= expected,
        "<": lambda actual, expected: actual < expected,
        "<=": lambda actual, expected: actual <= expected,
        "==": lambda actual, expected: actual == expected,
        "!=": lambda actual, expected: actual != expected,
    }

    constraint_metrics: dict[str, Any] = {}

    for index, constraint in enumerate(
        specification.get("constraints", []),
        start=1,
    ):
        entity_name = constraint["entity"]
        field_name = constraint["field"]
        operator = constraint["operator"]
        expected = constraint["value"]

        constraint_name = (
            constraint.get("name")
            or f"constraint_{index}"
        )

        predicate = operators.get(operator)

        violation_count = 0
        missing_field_count = 0
        evaluation_error_count = 0
        rows_checked = 0

        if predicate is None:
            evaluation_error_count += 1
            errors.append(
                f"{entity_name}.{field_name}: "
                f"unsupported constraint operator "
                f"{operator!r}."
            )

            constraint_metrics[constraint_name] = {
                "entity": entity_name,
                "field": field_name,
                "operator": operator,
                "expected": expected,
                "rows_checked": 0,
                "violation_count": 0,
                "missing_field_count": 0,
                "evaluation_error_count": evaluation_error_count,
            }
            continue

        field_type = field_types.get(
            entity_name,
            {},
        ).get(field_name)

        typed_expected = None

        try:
            typed_expected = convert_value(
                expected,
                field_type,
            )
        except (TypeError, ValueError) as exc:
            evaluation_error_count += 1
            errors.append(
                f"{entity_name}.{field_name}: "
                f"constraint comparison failed while "
                f"converting expected value "
                f"{expected!r}: {exc}"
            )

            constraint_metrics[constraint_name] = {
                "entity": entity_name,
                "field": field_name,
                "operator": operator,
                "expected": expected,
                "rows_checked": 0,
                "violation_count": 0,
                "missing_field_count": 0,
                "evaluation_error_count": evaluation_error_count,
            }
            continue

        for row_number, row in enumerate(
            iter_typed_rows(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
                field_types=field_types.get(entity_name, {}),
            ),
            start=1,
        ):
            rows_checked += 1

            if field_name not in row:
                missing_field_count += 1
                errors.append(
                    f"{entity_name}: constraint field "
                    f"{field_name!r} missing at row "
                    f"{row_number}."
                )
                continue

            actual = row[field_name]

            try:
                satisfied = predicate(
                    actual,
                    typed_expected,
                )
            except (TypeError, ValueError) as exc:
                evaluation_error_count += 1
                errors.append(
                    f"{entity_name}.{field_name}: "
                    f"constraint comparison failed at row "
                    f"{row_number}: {exc}"
                )
                continue

            if not satisfied:
                violation_count += 1
                errors.append(
                    f"{entity_name}.{field_name}: "
                    f"constraint violated at row "
                    f"{row_number}: "
                    f"{actual!r} {operator} "
                    f"{typed_expected!r}."
                )

        constraint_metrics[constraint_name] = {
            "entity": entity_name,
            "field": field_name,
            "operator": operator,
            "expected": expected,
            "rows_checked": rows_checked,
            "violation_count": violation_count,
            "missing_field_count": missing_field_count,
            "evaluation_error_count": evaluation_error_count,
        }

    constraint_evidence = {
        "constraints_checked": len(constraint_metrics),
        "constraints": constraint_metrics,
        "rows_checked": sum(
            metric["rows_checked"]
            for metric in constraint_metrics.values()
        ),
        "violation_count": sum(
            metric["violation_count"]
            for metric in constraint_metrics.values()
        ),
        "missing_field_count": sum(
            metric["missing_field_count"]
            for metric in constraint_metrics.values()
        ),
        "evaluation_error_count": sum(
            metric["evaluation_error_count"]
            for metric in constraint_metrics.values()
        ),
    }

    return constraint_metrics, constraint_evidence
