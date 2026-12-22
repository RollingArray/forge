"""
File: population.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Evaluates generated entity population completeness.

Responsibilities:
-----------------
- Count generated rows for each declared entity.
- Compare generated counts with requested population.
- Report population progress.
- Produce population completeness evidence.
"""
from __future__ import annotations

from typing import Any, Callable


def evaluate_population(
    *,
    validator: Any,
    entities: list[dict[str, Any]],
    data_model_id: str,
    job_id: str,
    report_progress: Callable[..., None],
    errors: list[str],
    evidence: Any,
) -> tuple[int, int, dict[str, Any]]:
    expected_rows = 0
    generated_rows = 0
    completeness_entities: dict[str, Any] = {}

    report_progress(
        stage='population_counts',
        status='STARTED',
        message='Counting generated rows across entities',
    )

    for entity in entities:
        entity_name = entity["name"]
        expected = (
            entity.get("population") or {}
        ).get("count", 0)

        actual = validator._count_rows(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
        )

        difference = actual - expected
        complete = actual == expected

        expected_rows += expected
        generated_rows += actual

        completeness_entities[entity_name] = {
            "requested_rows": expected,
            "generated_rows": actual,
            "difference": difference,
            "complete": complete,
        }

        if not complete:
            errors.append(
                f"{entity_name}: expected {expected:,} rows, "
                f"generated {actual:,}."
            )

    evidence.completeness = {
        "entities_checked": len(completeness_entities),
        "entities_complete": sum(
            1
            for metric in completeness_entities.values()
            if metric["complete"]
        ),
        "total_requested_rows": expected_rows,
        "total_generated_rows": generated_rows,
        "difference": generated_rows - expected_rows,
        "complete": (
            generated_rows == expected_rows
            and all(
                metric["complete"]
                for metric in completeness_entities.values()
            )
        ),
        "entities": completeness_entities,
    }

    return expected_rows, generated_rows, completeness_entities
