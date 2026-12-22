"""
File: generation_quality_analysis_service.py
Generation Quality Analysis Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Runs and persists quality analysis independently after generation has completed.

Responsibilities:
-----------------
- Require a completed job with verified artifacts and an immutable input snapshot.
- Build a quality profile from the snapshot, plan, and generated output.
- Persist the quality report separately from generation execution.
"""

from datetime import datetime
from typing import Any, Callable

from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.analysis.quality import GenerationQualityService
from app.services.generation.analysis.readiness_service import (
    GenerationAnalysisReadinessService,
)
from app.services.generation.persistence.quality_store import GenerationQualityStore


class GenerationQualityAnalysisService:
    """Run and persist quality analysis independently of validation."""

    def __init__(
        self,
        *,
        readiness_service: GenerationAnalysisReadinessService | None = None,
        quality_service: GenerationQualityService | None = None,
        quality_store: GenerationQualityStore | None = None,
    ) -> None:
        self._readiness_service = (
            readiness_service or GenerationAnalysisReadinessService()
        )
        self._quality_service = (
            quality_service
            or GenerationQualityService(
                artifact_reader=GenerationArtifactReader()
            )
        )
        self._quality_store = quality_store or GenerationQualityStore()

    @staticmethod
    def _elapsed_seconds(job: Any) -> float | None:
        started_at = job.started_at
        completed_at = job.completed_at

        if not isinstance(started_at, datetime):
            return None
        if not isinstance(completed_at, datetime):
            return None

        elapsed = (completed_at - started_at).total_seconds()
        return elapsed if elapsed >= 0 else None

    def run(
        self,
        *,
        data_model_id: str,
        job_id: str,
        progress_callback: Callable[..., None] | None = None,
    ) -> dict[str, Any]:
        """Analyze generated artifacts using the immutable input snapshot."""

        context = self._readiness_service.require_ready(
            data_model_id=data_model_id,
            job_id=job_id,
        )

        report = self._quality_service.build_quality_profile(
            specification=context.snapshot.specification,
            plan=context.plan,
            data_model_id=data_model_id,
            job_id=job_id,
            total_generated_rows=context.job.total_generated_rows,
            elapsed_seconds=self._elapsed_seconds(context.job),
            **({"progress_callback": progress_callback}
               if progress_callback is not None else {}),
        )

        self._quality_store.save(
            data_model_id=data_model_id,
            job_id=job_id,
            quality=report,
        )

        return report
