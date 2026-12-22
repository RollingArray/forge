"""File: quality_population.py
Generation Quality Implementation

Author:
-------
Ranjoy Sen

Purpose:
--------
Evaluate generated population fidelity.

Responsibilities:
-----------------
- Compare planned and generated row counts.
- Measure population fidelity rates.
- Access generated artifact row counts.
"""

from __future__ import annotations
import logging
from collections import Counter
from typing import Any, Callable
from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.planning.planner import GenerationPlan


class QualityPopulationMixin:
    def analyze_population_fidelity(
        self,
        *,
        specification: dict[str, Any],
        plan: GenerationPlan,
        data_model_id: str,
        job_id: str,
    ) -> dict[str, Any]:
        """Compare requested population with generated population."""

        entities: dict[str, Any] = {}

        for entity in specification.get("entities", []):
            entity_name = entity.get("name")
            requested = self._target_rows(plan, entity_name)
            actual = self._count_rows(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
            )

            entities[entity_name] = {
                "requested_rows": requested,
                "generated_rows": actual,
                "difference": actual - requested,
                "fidelity_rate": self._population_fidelity_rate(
                    requested=requested,
                    actual=actual,
                ),
            }

        total_requested = sum(
            metric["requested_rows"]
            for metric in entities.values()
        )
        total_generated = sum(
            metric["generated_rows"]
            for metric in entities.values()
        )

        return {
            "total_requested_rows": total_requested,
            "total_generated_rows": total_generated,
            "difference": total_generated - total_requested,
            "fidelity_rate": self._population_fidelity_rate(
                requested=total_requested,
                actual=total_generated,
            ),
            "entities": entities,
        }
    @staticmethod
    def _population_fidelity_rate(
        *,
        requested: int,
        actual: int,
    ) -> float | None:
        """Measure row-count agreement on a bounded 0-to-1 scale."""

        if requested == 0:
            return None

        return max(
            0.0,
            1.0 - abs(actual - requested) / requested,
        )
    def _target_rows(
        self,
        plan: GenerationPlan,
        entity_name: str,
    ) -> int:
        for entity in plan.entities:
            if entity.entity_name == entity_name:
                return entity.target_rows
        return 0
    def _count_rows(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
    ) -> int:
        return sum(
            1
            for _ in self._artifact_reader.iter_entity_chunks(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
            )
        )
