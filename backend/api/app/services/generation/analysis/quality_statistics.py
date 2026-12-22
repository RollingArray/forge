"""File: quality_statistics.py
Generation Quality Implementation

Author:
-------
Ranjoy Sen

Purpose:
--------
Measure statistical fidelity of generated data.

Responsibilities:
-----------------
- Calculate numeric statistics.
- Compare statistical characteristics.
- Report statistical fidelity results.
"""

from __future__ import annotations
import logging
from collections import Counter
from typing import Any, Callable
from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.planning.planner import GenerationPlan


class QualityStatisticsMixin:
    @staticmethod
    def _numeric_statistics(
        values: list[str],
    ) -> dict[str, Any] | None:
        """Calculate descriptive statistics for numeric values."""

        numeric_values: list[float] = []

        for value in values:
            try:
                numeric_values.append(float(value))
            except (TypeError, ValueError):
                return None

        if not numeric_values:
            return None

        ordered = sorted(numeric_values)
        count = len(ordered)

        def percentile(percent: float) -> float:
            if count == 1:
                return ordered[0]

            position = (count - 1) * percent
            lower = int(position // 1)
            upper = int(-(-position // 1))

            if lower == upper:
                return ordered[lower]

            weight = position - lower

            return (
                ordered[lower] * (1.0 - weight)
                + ordered[upper] * weight
            )

        mean = sum(ordered) / count

        variance = (
            sum((value - mean) ** 2 for value in ordered)
            / count
        )

        return {
            "count": count,
            "minimum": ordered[0],
            "maximum": ordered[-1],
            "mean": mean,
            "standard_deviation": variance ** 0.5,
            "p50": percentile(0.50),
            "p95": percentile(0.95),
        }
    def analyze_statistical_fidelity(
        self,
        *,
        specification: dict[str, Any],
        data_model_id: str,
        job_id: str,
    ) -> dict[str, Any]:
        """Report descriptive statistics for numeric generated fields."""

        fields: dict[str, Any] = {}

        for entity in specification.get("entities", []):
            entity_name = entity.get("name")

            field_values: dict[str, list[str]] = {
                field.get("name"): []
                for field in entity.get("fields", [])
            }

            for row in self._artifact_reader.iter_entity_chunks(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
            ):
                for field_name in field_values:
                    value = row.get(field_name)

                    if value not in (None, ""):
                        field_values[field_name].append(value)

            for field_name, values in field_values.items():
                statistics = self._numeric_statistics(values)

                if statistics is None:
                    continue

                fields[f"{entity_name}.{field_name}"] = {
                    "entity": entity_name,
                    "field": field_name,
                    "statistics": statistics,
                }

        return {
            "numeric_fields_analyzed": len(fields),
            "fields": fields,
        }
