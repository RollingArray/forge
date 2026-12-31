"""File: quality_distribution.py
Generation Quality Implementation

Author:
-------
Ranjoy Sen

Purpose:
--------
Measure distribution fidelity of generated data.

Responsibilities:
-----------------
- Analyze generated value distributions.
- Calculate distribution frequencies.
- Report distribution fidelity results.
"""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes
import logging
from collections import Counter
from decimal import Decimal, InvalidOperation
from typing import Any, Callable
from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.planning.planner import GenerationPlan


class QualityDistributionMixin:
    def analyze_distribution_fidelity(
        self,
        *,
        specification: dict[str, Any],
        data_model_id: str,
        job_id: str,
    ) -> dict[str, Any]:
        """Measure declared categorical distributions against observations."""

        fields: dict[str, Any] = {}

        for entity in specification.get("entities", []):
            entity_name = entity.get("name")

            for field in entity.get("fields", []):
                field_name = field.get("name")
                generation = field.get("generation") or {}
                distribution = generation.get("distribution")

                if distribution != specification_codes.DISTRIBUTION_CATEGORICAL:
                    continue

                parameters = generation.get("parameters") or {}
                values = parameters.get("values")
                field_key = f"{entity_name}.{field_name}"

                if not isinstance(values, list) or not values:
                    fields[field_key] = {
                        "entity": entity_name,
                        "field": field_name,
                        "distribution": distribution,
                        "measurement_status": "INVALID_CONFIGURATION",
                        "invalid_reason": (
                            "Categorical distribution requires a non-empty "
                            "list of configured values."
                        ),
                        "rows_observed": None,
                        "rows_total": None,
                        "missing_count": None,
                        "missing_rate": None,
                        "declared_category_count": 0,
                        "observed_category_count": 0,
                        "category_coverage": None,
                        "maximum_absolute_probability_difference": None,
                        "declared_values": values if isinstance(values, list) else [],
                        "values": {},
                        "unexpected_category_count": 0,
                        "unexpected_categories": {},
                    }
                    continue

                # Missing weights retain the legacy equal distribution.
                # Explicitly supplied null or invalid weights are rejected.
                if "weights" not in parameters:
                    configured_weights = [Decimal("1")] * len(values)
                else:
                    raw_weights = parameters["weights"]

                    if (
                        not isinstance(raw_weights, list)
                        or len(raw_weights) != len(values)
                    ):
                        raw_weights = None

                    configured_weights = []
                    if raw_weights is not None:
                        try:
                            configured_weights = [
                                Decimal(str(weight))
                                if not isinstance(weight, bool)
                                else Decimal("-1")
                                for weight in raw_weights
                            ]
                        except (InvalidOperation, TypeError, ValueError):
                            configured_weights = []

                    if (
                        len(configured_weights) != len(values)
                        or any(
                            not weight.is_finite() or weight < 0
                            for weight in configured_weights
                        )
                        or not any(
                            weight > 0 for weight in configured_weights
                        )
                    ):
                        fields[field_key] = {
                            "entity": entity_name,
                            "field": field_name,
                            "distribution": distribution,
                            "measurement_status": "INVALID_CONFIGURATION",
                            "invalid_reason": (
                                "Categorical weights must match the configured "
                                "values and contain finite non-negative numbers "
                                "with a positive total."
                            ),
                            "rows_observed": None,
                            "rows_total": None,
                            "missing_count": None,
                            "missing_rate": None,
                            "declared_category_count": 0,
                            "observed_category_count": 0,
                            "category_coverage": None,
                            "maximum_absolute_probability_difference": None,
                            "declared_values": [str(value) for value in values],
                            "values": {},
                            "unexpected_category_count": 0,
                            "unexpected_categories": {},
                        }
                        continue

                observed_counts, rows_total, missing_count = (
                    self._distribution_counts(
                        data_model_id=data_model_id,
                        job_id=job_id,
                        entity_name=entity_name,
                        field_name=field_name,
                    )
                )

                observed_total = sum(observed_counts.values())

                # Aggregate duplicate stringified categories, preserving
                # the probability contributed by each configured entry.
                configured_counts: dict[str, Decimal] = {}
                for value, weight in zip(values, configured_weights):
                    key = str(value)
                    configured_counts[key] = (
                        configured_counts.get(key, Decimal("0")) + weight
                    )

                configured_total = sum(
                    configured_counts.values(), Decimal("0")
                )
                value_metrics: dict[str, Any] = {}
                probability_differences: list[float] = []

                for value_string, configured_weight in configured_counts.items():
                    expected_probability = float(
                        configured_weight / configured_total
                    )
                    observed_count = observed_counts.get(value_string, 0)
                    observed_probability = (
                        observed_count / observed_total
                        if observed_total
                        else None
                    )
                    absolute_difference = (
                        abs(observed_probability - expected_probability)
                        if observed_probability is not None
                        else None
                    )

                    if absolute_difference is not None:
                        probability_differences.append(absolute_difference)

                    value_metrics[value_string] = {
                        "observed_count": observed_count,
                        "observed_probability": observed_probability,
                        "expected_probability": expected_probability,
                        "absolute_probability_difference": absolute_difference,
                    }

                declared_categories = set(configured_counts)
                unexpected_categories = {
                    value: count
                    for value, count in observed_counts.items()
                    if value not in declared_categories
                }

                declared_category_count = len(configured_counts)
                observed_category_count = sum(
                    1
                    for value_string in configured_counts
                    if observed_counts.get(value_string, 0) > 0
                )

                fields[field_key] = {
                    "entity": entity_name,
                    "field": field_name,
                    "distribution": distribution,
                    "measurement_status": (
                        "AVAILABLE" if rows_total > 0 else "UNAVAILABLE"
                    ),
                    "rows_observed": observed_total,
                    "rows_total": rows_total,
                    "missing_count": missing_count,
                    "missing_rate": (
                        missing_count / rows_total
                        if rows_total
                        else None
                    ),
                    "declared_category_count": declared_category_count,
                    "observed_category_count": observed_category_count,
                    "category_coverage": (
                        observed_category_count / declared_category_count
                        if rows_total > 0 and declared_category_count
                        else None
                    ),
                    "maximum_absolute_probability_difference": (
                        max(probability_differences)
                        if probability_differences
                        else None
                    ),
                    "declared_values": [
                        str(value)
                        for value in values
                    ],
                    "values": value_metrics,
                    "unexpected_category_count": len(unexpected_categories),
                    "unexpected_categories": unexpected_categories,
                }

        return {
            "fields_analyzed": len(fields),
            "fields": fields,
        }
    def _distribution_counts(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        field_name: str,
    ) -> tuple[Counter[str], int, int]:
        counts: Counter[str] = Counter()
        rows_total = 0
        missing_count = 0

        for row in self._artifact_reader.iter_entity_chunks(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
        ):
            rows_total += 1
            value = row.get(field_name)
            if value in (None, ""):
                missing_count += 1
            else:
                counts[str(value)] += 1

        return counts, rows_total, missing_count
