"""File: quality_performance.py
Generation Quality Implementation

Author:
-------
Ranjoy Sen

Purpose:
--------
Measure generation execution performance.

Responsibilities:
-----------------
- Calculate generation performance metrics.
- Measure individual quality dimensions.
- Handle elapsed-time measurements.
"""

from __future__ import annotations
import logging

logger = logging.getLogger(__name__)
from collections import Counter
from typing import Any, Callable
from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.planning.planner import GenerationPlan


class QualityPerformanceMixin:
    @staticmethod
    def analyze_performance(
        *,
        total_generated_rows: int,
        elapsed_seconds: float | None,
    ) -> dict[str, Any]:
        """Report generation performance from completed execution."""

        if elapsed_seconds is None or elapsed_seconds < 0:
            return {
                "available": False,
            }

        return {
            "available": True,
            "total_generated_rows": total_generated_rows,
            "elapsed_seconds": elapsed_seconds,
            "rows_per_second": (
                total_generated_rows / elapsed_seconds
                if elapsed_seconds > 0
                else None
            ),
        }
    def _measure_dimension(
        self,
        *,
        dimension: str,
        job_id: str,
        measurement: Callable[[], dict[str, Any]],
    ) -> dict[str, Any]:
        """Evaluate one quality dimension without affecting other measurements."""

        try:
            return measurement()
        except Exception:
            logger.exception(
                "Quality dimension %s failed for job %s.",
                dimension,
                job_id,
            )
            return {
                "measurement_status": "FAILED",
                "error": "Quality measurement failed.",
            }
