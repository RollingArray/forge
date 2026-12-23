"""
File: generation_analysis_status_store.py
Generation Analysis Status Store

Author:
-------
Ranjoy Sen

Purpose:
--------
Persists lifecycle and progress records for independent generation analysis runs.

Responsibilities:
-----------------
- Queue validation and quality analysis attempts with run identity.
- Persist progress and terminal status transitions safely.
- Recover active attempts and fence stale workers from updating newer runs.
"""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.core.data_paths import DATA_MODEL_ROOT
from app.models.generation_analysis_model import (
    GenerationAnalysisProgress,
    GenerationAnalysisStatusRecord,
)
from app.models.generation_analysis_model import (
    GenerationAnalysisStatus as AnalysisStatus,
)
from app.repositories.file_lock import file_lock_transaction
from app.repositories.file_persistence import (
    atomic_write_text,
    generation_file_lock,
)
from app.services.generation.persistence.checkpoint_store import (
    GenerationCheckpointStore,
)


class GenerationAnalysisStatusStore:
    """Durable lifecycle records for validation and quality analysis."""

    def __init__(self, root: Path | None = None) -> None:
        self._root = root or (DATA_MODEL_ROOT)

    @staticmethod
    def _now() -> datetime:
        return datetime.now(UTC)

    def _status_path(self, data_model_id: str, job_id: str, analysis_type: str) -> Path:
        if analysis_type not in {"validation", "quality"}:
            raise ValueError(f"Unsupported analysis type: {analysis_type}")
        GenerationCheckpointStore._validate_path_component(
            data_model_id, "data_model_id"
        )
        GenerationCheckpointStore._validate_path_component(job_id, "job_id")
        return (
            self._root
            / data_model_id
            / "generation"
            / job_id
            / "analysis"
            / f"{analysis_type}.json"
        )

    def _read_locked(self, path: Path) -> GenerationAnalysisStatusRecord | None:
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            return GenerationAnalysisStatusRecord.model_validate(payload)
        except Exception as exc:
            raise ValueError(f"Analysis status record is unreadable: {path}") from exc

    @staticmethod
    def _write_locked(path: Path, record: GenerationAnalysisStatusRecord) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(path, record.model_dump_json(indent=2) + "\n")

    def get(
        self, *, data_model_id: str, job_id: str, analysis_type: str
    ) -> GenerationAnalysisStatusRecord | None:
        path = self._status_path(data_model_id, job_id, analysis_type)
        with generation_file_lock(path):
            record = self._read_locked(path)
        if record is not None and (
            record.data_model_id != data_model_id
            or record.job_id != job_id
            or record.analysis_type != analysis_type
        ):
            raise ValueError("Analysis status identity does not match its path.")
        return record

    def queue(
        self, *, data_model_id: str, job_id: str, analysis_type: str
    ) -> tuple[GenerationAnalysisStatusRecord, bool]:
        """Return (record, should_schedule). Active runs are never duplicated."""
        path = self._status_path(data_model_id, job_id, analysis_type)
        now = self._now()
        with generation_file_lock(path):
            previous = self._read_locked(path)
            if previous is not None and previous.status in {
                AnalysisStatus.QUEUED,
                AnalysisStatus.RUNNING,
            }:
                return previous, False

            record = GenerationAnalysisStatusRecord(
                data_model_id=data_model_id,
                job_id=job_id,
                analysis_type=analysis_type,
                status=AnalysisStatus.QUEUED,
                run_id=str(uuid4()),
                attempt_count=(previous.attempt_count + 1) if previous else 1,
                created_at=previous.created_at if previous else now,
                queued_at=now,
                started_at=None,
                completed_at=None,
                updated_at=now,
                error=None,
                progress=None,
            )
            self._write_locked(path, record)
            return record, True

    def mark_running(
        self, record: GenerationAnalysisStatusRecord
    ) -> GenerationAnalysisStatusRecord | None:
        path = self._status_path(
            record.data_model_id, record.job_id, record.analysis_type
        )
        with generation_file_lock(path):
            current = self._read_locked(path)
            if (
                current is None
                or current.run_id != record.run_id
                or current.status != AnalysisStatus.QUEUED
            ):
                return None
            now = self._now()
            updated = current.model_copy(
                update={
                    "status": AnalysisStatus.RUNNING,
                    "started_at": now,
                    "updated_at": now,
                }
            )
            self._write_locked(path, updated)
            return updated

    def record_progress(
        self,
        record: GenerationAnalysisStatusRecord,
        progress: GenerationAnalysisProgress,
    ) -> GenerationAnalysisStatusRecord | None:
        """Persist the latest progress for the currently running attempt.

        Stale attempts and terminal records cannot overwrite current state.
        """
        path = self._status_path(
            record.data_model_id, record.job_id, record.analysis_type
        )
        with generation_file_lock(path):
            current = self._read_locked(path)
            if (
                current is None
                or current.run_id != record.run_id
                or current.status != AnalysisStatus.RUNNING
            ):
                return None

            now = self._now()
            updated_progress = progress.model_copy(update={"updated_at": now})
            updated = current.model_copy(
                update={"progress": updated_progress, "updated_at": now}
            )
            self._write_locked(path, updated)
            return updated

    def complete(
        self, record: GenerationAnalysisStatusRecord
    ) -> GenerationAnalysisStatusRecord | None:
        return self._finish(record, status=AnalysisStatus.COMPLETED, error=None)

    def fail(
        self, record: GenerationAnalysisStatusRecord, error: str
    ) -> GenerationAnalysisStatusRecord | None:
        return self._finish(record, status=AnalysisStatus.FAILED, error=error[:4000])

    def _finish(
        self,
        record: GenerationAnalysisStatusRecord,
        *,
        status: AnalysisStatus,
        error: str | None,
    ) -> GenerationAnalysisStatusRecord | None:
        path = self._status_path(
            record.data_model_id, record.job_id, record.analysis_type
        )
        with generation_file_lock(path):
            current = self._read_locked(path)
            if (
                current is None
                or current.run_id != record.run_id
                or current.status != AnalysisStatus.RUNNING
            ):
                return None
            now = self._now()
            updated = current.model_copy(
                update={
                    "status": status,
                    "completed_at": now,
                    "updated_at": now,
                    "error": error,
                }
            )
            self._write_locked(path, updated)
            return updated

    def recover_active(self) -> list[GenerationAnalysisStatusRecord]:
        """Requeue QUEUED/RUNNING records after restart, fencing old run IDs."""
        recovered: list[GenerationAnalysisStatusRecord] = []
        if not self._root.exists():
            return recovered

        for path in self._root.glob("*/generation/*/analysis/*.json"):
            analysis_type = path.stem
            if analysis_type not in {"validation", "quality"}:
                continue
            with generation_file_lock(path):
                current = self._read_locked(path)
                if current is None or current.status not in {
                    AnalysisStatus.QUEUED,
                    AnalysisStatus.RUNNING,
                }:
                    continue
                now = self._now()
                updated = current.model_copy(
                    update={
                        "status": AnalysisStatus.QUEUED,
                        "run_id": str(uuid4()),
                        "queued_at": now,
                        "started_at": None,
                        "completed_at": None,
                        "updated_at": now,
                        "error": None,
                        "progress": None,
                    }
                )
                self._write_locked(path, updated)
                recovered.append(updated)
        return recovered

    @contextmanager
    def execution_lease(
        self, *, data_model_id: str, job_id: str, analysis_type: str
    ) -> Iterator[bool]:
        """Acquire a non-blocking lease independent of the generation lease."""
        path = self._status_path(data_model_id, job_id, analysis_type)
        lease_path = path.with_suffix(".execution.lock")
        lease_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with file_lock_transaction(lease_path, timeout=0.0):
                yield True
        except TimeoutError:
            yield False
