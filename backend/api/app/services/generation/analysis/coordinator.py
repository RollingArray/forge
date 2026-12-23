"""
File: generation_analysis_coordinator.py
Generation Analysis Coordinator

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates queued validation and quality analysis work independently of generation execution.

Responsibilities:
-----------------
- Submit and execute analysis jobs using background workers.
- Dispatch each analysis type to its corresponding analysis service.
- Persist progress, completion, failure, and recovery state through the status store.
"""

from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

from app.models.generation_analysis_model import (
    GenerationAnalysisProgress,
    GenerationAnalysisStatusRecord,
)
from app.models.generation_analysis_model import (
    GenerationAnalysisProgressStatus as ProgressStatus,
)
from app.models.generation_analysis_model import (
    GenerationAnalysisStatus as AnalysisStatus,
)
from app.services.generation.analysis.status_store import (
    GenerationAnalysisStatusStore,
)


class GenerationAnalysisCoordinator:
    """Schedules and executes validation and quality as independent jobs."""

    def __init__(
        self,
        *,
        status_store: GenerationAnalysisStatusStore | None = None,
        validation_service: Any | None = None,
        quality_service: Any | None = None,
        event_broker: Any | None = None,
        max_workers: int = 2,
    ) -> None:
        if max_workers < 1:
            raise ValueError("max_workers must be at least 1.")

        self._status_store = status_store or GenerationAnalysisStatusStore()
        self._event_broker = event_broker

        if validation_service is None:
            from app.services.generation.analysis.validation_service import (
                GenerationValidationAnalysisService,
            )

            validation_service = GenerationValidationAnalysisService()

        if quality_service is None:
            from app.services.generation.analysis.quality_service import (
                GenerationQualityAnalysisService,
            )

            quality_service = GenerationQualityAnalysisService()

        self._services = {
            "validation": validation_service,
            "quality": quality_service,
        }
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="generation-analysis",
        )

    def submit(self, record: GenerationAnalysisStatusRecord) -> Future:
        """Schedule a previously queued analysis record."""
        if record.analysis_type not in self._services:
            raise ValueError(f"Unsupported analysis type: {record.analysis_type}")
        if record.status != AnalysisStatus.QUEUED:
            raise ValueError("Only QUEUED analysis records can be submitted.")
        return self._executor.submit(self.execute, record)

    def recover_and_submit(self) -> list[Future]:
        """Requeue interrupted analyses and schedule their recovered records."""
        records = self._status_store.recover_active()
        return [self.submit(record) for record in records]

    def execute(
        self, record: GenerationAnalysisStatusRecord
    ) -> GenerationAnalysisStatusRecord | None:
        """Run one analysis under its own cross-process execution lease."""
        with self._status_store.execution_lease(
            data_model_id=record.data_model_id,
            job_id=record.job_id,
            analysis_type=record.analysis_type,
        ) as acquired:
            if not acquired:
                return None

            running = self._status_store.mark_running(record)
            if running is None:
                return None

            def publish_persisted(
                updated: GenerationAnalysisStatusRecord | None,
            ) -> None:
                """Publish only state accepted by the authoritative status store."""
                if updated is None or self._event_broker is None:
                    return
                try:
                    self._event_broker.publish(updated)
                except Exception:
                    # Live delivery is observability, never a reason to fail analysis.
                    return

            publish_persisted(running)

            def report_progress(**values: Any) -> None:
                """Persist progress before publishing its latest snapshot."""
                try:
                    progress = GenerationAnalysisProgress.create(**values)
                    updated = self._status_store.record_progress(running, progress)
                    publish_persisted(updated)
                except Exception:
                    # Progress is observability, never a reason to fail analysis.
                    return

            report_progress(
                stage="initialization",
                status=ProgressStatus.STARTED,
                message=f"Preparing {record.analysis_type} analysis",
            )

            try:
                self._services[record.analysis_type].run(
                    data_model_id=record.data_model_id,
                    job_id=record.job_id,
                    progress_callback=report_progress,
                )
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                report_progress(
                    stage="analysis",
                    status=ProgressStatus.FAILED,
                    message=(
                        f"{record.analysis_type.capitalize()} analysis failed: "
                        f"{str(exc)[:400]}"
                    ),
                )
                failed = self._status_store.fail(running, error)
                publish_persisted(failed)
                return failed

            report_progress(
                stage="complete",
                status=ProgressStatus.COMPLETED,
                message=f"{record.analysis_type.capitalize()} analysis completed",
            )
            completed = self._status_store.complete(running)
            publish_persisted(completed)
            return completed

    def shutdown(self, *, wait: bool = True) -> None:
        self._executor.shutdown(wait=wait)
