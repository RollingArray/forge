"""File: event_diagnostics.py

Generation Event Diagnostics

Author:
-------
Ranjoy Sen

Purpose:
--------
Collect and expose generation event broker diagnostics.

Responsibilities:
-----------------
- Maintain per-job event delivery counters.
- Track active jobs and completed diagnostic retention.
- Record publication, scheduling, queueing, and failure metrics.
- Return consistent snapshots of diagnostic evidence.
"""

from typing import Any


class GenerationEventDiagnosticsMixin:
    @property
    def diagnostics_enabled(self) -> bool:
        """Whether diagnostic collection is enabled for this broker."""
        return self._diagnostics_enabled
    def _trim_completed_diagnostics_locked(self) -> None:
        """Evict oldest completed diagnostics while over the retention limit."""

        completed_count = sum(
            key not in self._active_diagnostic_jobs
            for key in self._diagnostics
        )

        while completed_count > self._max_diagnostic_jobs:
            completed_key = next(
                (
                    key
                    for key in self._diagnostics
                    if key not in self._active_diagnostic_jobs
                ),
                None,
            )

            if completed_key is None:
                return

            self._diagnostics.pop(completed_key, None)
            completed_count -= 1
    def begin_job_diagnostics(
        self,
        *,
        data_model_id: str,
        job_id: str,
    ) -> None:
        """Protect a running job's counters from completed-job eviction."""

        if not self._diagnostics_enabled:
            return

        key = (data_model_id, job_id)

        with self._lock:
            self._active_diagnostic_jobs[key] = (
                self._active_diagnostic_jobs.get(key, 0) + 1
            )

            if key in self._diagnostics:
                self._diagnostics.move_to_end(key)
    def end_job_diagnostics(
        self,
        *,
        data_model_id: str,
        job_id: str,
    ) -> None:
        """Release active protection and enforce completed-job retention."""

        if not self._diagnostics_enabled:
            return

        key = (data_model_id, job_id)

        with self._lock:
            active_count = self._active_diagnostic_jobs.get(key, 0)

            if active_count <= 1:
                self._active_diagnostic_jobs.pop(key, None)
            else:
                self._active_diagnostic_jobs[key] = active_count - 1

            if key in self._diagnostics:
                self._diagnostics.move_to_end(key)

            self._trim_completed_diagnostics_locked()
    @staticmethod
    def _new_diagnostics() -> dict[str, dict[str, Any]]:
        return {
            "published_by_type": {},
            "scheduled_by_type": {},
            "schedule_failed_by_type": {},
            "queued_by_type": {},
            "delivery_failed_by_type": {},
            "published_by_entity": {},
            "scheduled_by_entity": {},
            "queued_by_entity": {},
            "delivery_failed_by_entity": {},
        }
    @staticmethod
    def _increment(bucket: dict[str, int], key: str) -> None:
        bucket[key] = bucket.get(key, 0) + 1
    def _record_diagnostic_locked(
        self,
        *,
        data_model_id: str,
        job_id: str,
        metric: str,
        event_type: str,
        entity_name: str,
    ) -> None:
        if not self._diagnostics_enabled:
            return

        key = (data_model_id, job_id)
        diagnostics = self._diagnostics.get(key)

        if diagnostics is None:
            diagnostics = self._new_diagnostics()
            self._diagnostics[key] = diagnostics
        else:
            self._diagnostics.move_to_end(key)

        self._increment(diagnostics[f"{metric}_by_type"], event_type)

        entity_bucket = diagnostics.get(f"{metric}_by_entity")
        if entity_bucket is not None:
            entity_counts = entity_bucket.setdefault(entity_name, {})
            self._increment(entity_counts, event_type)

        # Trim only after recording the event. This preserves the new entry
        # when older entries are active, while enforcing normal retention
        # whenever completed entries can be evicted.
        self._trim_completed_diagnostics_locked()
    def diagnostics_snapshot(
        self,
        *,
        data_model_id: str,
        job_id: str,
    ) -> dict[str, dict[str, Any]]:
        """Return a consistent copy of aggregate broker counters."""

        if not self._diagnostics_enabled:
            return self._new_diagnostics()

        key = (data_model_id, job_id)
        with self._lock:
            diagnostics = self._diagnostics.get(
                key,
                self._new_diagnostics(),
            )
            return {
                "published_by_type": dict(diagnostics["published_by_type"]),
                "scheduled_by_type": dict(diagnostics["scheduled_by_type"]),
                "schedule_failed_by_type": dict(
                    diagnostics["schedule_failed_by_type"]
                ),
                "queued_by_type": dict(diagnostics["queued_by_type"]),
                "delivery_failed_by_type": dict(
                    diagnostics["delivery_failed_by_type"]
                ),
                "published_by_entity": {
                    entity: dict(counts)
                    for entity, counts
                    in diagnostics["published_by_entity"].items()
                },
                "scheduled_by_entity": {
                    entity: dict(counts)
                    for entity, counts
                    in diagnostics["scheduled_by_entity"].items()
                },
                "queued_by_entity": {
                    entity: dict(counts)
                    for entity, counts
                    in diagnostics["queued_by_entity"].items()
                },
                "delivery_failed_by_entity": {
                    entity: dict(counts)
                    for entity, counts
                    in diagnostics["delivery_failed_by_entity"].items()
                },
            }
