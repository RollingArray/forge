"""
File: quality.py
Generation Quality Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Measures the quality characteristics of generated datasets and their execution.

Responsibilities:
-----------------
- Evaluate population and distribution fidelity from generated artifacts.
- Assess relationship and identity-space characteristics.
- Produce quality dimensions and report progress while isolating measurement failures.
"""
from __future__ import annotations

import logging
from collections import Counter
from typing import Any, Callable

from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.planning.planner import GenerationPlan


logger = logging.getLogger(__name__)


from app.services.generation.analysis.quality_population import QualityPopulationMixin
from app.services.generation.analysis.quality_statistics import QualityStatisticsMixin
from app.services.generation.analysis.quality_identity import QualityIdentityMixin
from app.services.generation.analysis.quality_relationships import QualityRelationshipsMixin
from app.services.generation.analysis.quality_distribution import QualityDistributionMixin
from app.services.generation.analysis.quality_performance import QualityPerformanceMixin

class GenerationQualityService(
    QualityPopulationMixin,
    QualityStatisticsMixin,
    QualityIdentityMixin,
    QualityRelationshipsMixin,
    QualityDistributionMixin,
    QualityPerformanceMixin,
):
    """Measure quality characteristics of generated data."""

    def __init__(
        self,
        *,
        artifact_reader: GenerationArtifactReader,
    ) -> None:
        self._artifact_reader = artifact_reader







    def build_quality_profile(
        self,
        *,
        specification: dict[str, Any],
        plan: GenerationPlan,
        data_model_id: str,
        job_id: str,
        total_generated_rows: int,
        elapsed_seconds: float | None,
        progress_callback: Callable[..., None] | None = None,
    ) -> dict[str, Any]:
        """Build the measurable FORGE quality profile."""

        def measure_dimension(
            *,
            dimension: str,
            measurement: Callable[[], dict[str, Any]],
        ) -> dict[str, Any]:
            def report(status: str, message: str) -> None:
                if progress_callback is None:
                    return
                try:
                    progress_callback(
                        stage=dimension,
                        status=status,
                        message=message,
                        unit="dimensions",
                    )
                except Exception:
                    logger.debug(
                        "Quality progress callback failed for %s.",
                        dimension,
                        exc_info=True,
                    )

            report(
                "STARTED",
                f"Measuring {dimension.replace('_', ' ')}",
            )

            result = self._measure_dimension(
                dimension=dimension,
                job_id=job_id,
                measurement=measurement,
            )

            failed = result.get("measurement_status") == "FAILED"

            report(
                "FAILED" if failed else "COMPLETED",
                (
                    f"{dimension.replace('_', ' ').capitalize()} "
                    "measurement failed"
                    if failed
                    else (
                        f"Completed "
                        f"{dimension.replace('_', ' ')} measurement"
                    )
                ),
            )

            return result

        return {
            "population_fidelity": measure_dimension(
                dimension="population_fidelity",
                measurement=lambda: self.analyze_population_fidelity(
                    specification=specification,
                    plan=plan,
                    data_model_id=data_model_id,
                    job_id=job_id,
                ),
            ),
            "distribution_fidelity": measure_dimension(
                dimension="distribution_fidelity",
                measurement=lambda: self.analyze_distribution_fidelity(
                    specification=specification,
                    data_model_id=data_model_id,
                    job_id=job_id,
                ),
            ),
            "relationship_fidelity": measure_dimension(
                dimension="relationship_fidelity",
                measurement=lambda: self.analyze_relationship_fidelity(
                    specification=specification,
                    plan=plan,
                    data_model_id=data_model_id,
                    job_id=job_id,
                ),
            ),
            "identity_space_utilization": measure_dimension(
                dimension="identity_space_utilization",
                measurement=lambda: self.analyze_identity_space_utilization(
                    specification=specification,
                    plan=plan,
                    data_model_id=data_model_id,
                    job_id=job_id,
                ),
            ),
            "statistical_fidelity": measure_dimension(
                dimension="statistical_fidelity",
                measurement=lambda: self.analyze_statistical_fidelity(
                    specification=specification,
                    data_model_id=data_model_id,
                    job_id=job_id,
                ),
            ),
            "performance": measure_dimension(
                dimension="performance",
                measurement=lambda: self.analyze_performance(
                    total_generated_rows=total_generated_rows,
                    elapsed_seconds=elapsed_seconds,
                ),
            ),
        }
