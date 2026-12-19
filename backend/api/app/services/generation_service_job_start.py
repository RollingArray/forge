"""Generation Job Startup

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates startup of new and existing generation jobs under an execution lease.

Responsibilities:
-----------------
- Expose the generation job startup operation.
- Acquire the execution lease before starting a job.
- Delegate existing-job recovery to the start-recovery component.
- Coordinate startup with the generation job lifecycle."""

from __future__ import annotations

from pathlib import Path

from app.models.generation_model import GenerationJobStatus
from app.services.generation_service_start_recovery import GenerationServiceStartRecoveryMixin


class GenerationServiceJobStartMixin:
    def start_job(
        self,
        data_model_id: str,
        job_id: str,
        *,
        _service_file,
        _execution_lease,
        _uuid_factory,
    ) -> GenerationJobResponse | None:
        """Prepare a generation job while holding its execution lease."""
        job_directory = (
            Path(_service_file).resolve().parents[2]
            / "data"
            / "data_model"
            / data_model_id
            / "generation"
            / job_id
        )
        with _execution_lease(job_directory, timeout=0.0):
            return self._start_job_under_lease(
                data_model_id=data_model_id,
                job_id=job_id,
                _uuid_factory=_uuid_factory,
            )
    def _start_job_under_lease(
        self,
        data_model_id: str,
        job_id: str,
        *,
        _uuid_factory,
    ) -> GenerationJobResponse | None:
        """Choose fresh preparation or recovery while the lease is held."""
        job = self._get_or_load_job(
            data_model_id=data_model_id,
            job_id=job_id,
        )
        if job is None:
            return None

        worker_key = (data_model_id, job_id)
        with self._worker_lock:
            if worker_key in self._active_workers:
                raise ValueError(
                    f"Generation job '{job_id}' already has a scheduled "
                    "or active worker."
                )

        if job.status in {
            GenerationJobStatus.INTERRUPTED,
            GenerationJobStatus.FAILED,
            GenerationJobStatus.PARTIALLY_COMPLETED,
            GenerationJobStatus.PAUSED,
            GenerationJobStatus.CANCELLED,
        }:
            return GenerationServiceStartRecoveryMixin._resume_existing_job_under_lease(
                self,
                data_model_id=data_model_id,
                job_id=job_id,
                job=job,
                worker_key=worker_key,
                _uuid_factory=_uuid_factory,
            )

        if job.status != GenerationJobStatus.CREATED:
            raise ValueError(
                f"Generation job '{job_id}' cannot be started from "
                f"status '{job.status}'."
            )

        return self._prepare_created_job_under_lease(
            data_model_id=data_model_id,
            job_id=job_id,
            job=job,
            worker_key=worker_key,
            _uuid_factory=_uuid_factory,
        )
