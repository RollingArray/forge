"""Generation Worker Execution Lifecycle

Author:
-------
Ranjoy Sen

Purpose:
--------
Manages the lifecycle of a scheduled generation worker.

Responsibilities:
-----------------
- Own the scheduled worker execution lifecycle.
- Coordinate worker execution with persisted job state.
- Handle file-lock acquisition failures during execution.
- Return the resulting generation job response."""


from app.constants.generation_events import GenerationEventType
from app.core.data_paths import DATA_MODEL_ROOT
from app.repositories.file_lock import FileLockTimeout
from app.models.generation_model import (
    GenerationJobResponse,
    GenerationJobStatus,
    GenerationLifecyclePhase,
)

class GenerationServiceExecutionMixin:
    """Own the lifecycle of a scheduled generation worker."""

    def _execute_job_lifecycle(
            self,
            data_model_id: str,
            job_id: str,
            attempt_id: str | None = None,
        _execution_lease=None,
        ) -> None:
            """Execute only the exact attempt persisted by the scheduler."""

            worker_key = (data_model_id, job_id)

            if not isinstance(attempt_id, str) or not attempt_id.strip():
                return

            with self._worker_lock:
                if worker_key not in self._active_workers:
                    return

            diagnostics_enabled = self._event_broker.diagnostics_enabled

            if diagnostics_enabled:
                self._event_broker.begin_job_diagnostics(
                    data_model_id=data_model_id,
                    job_id=job_id,
                )

            try:
                job_directory = (
                    DATA_MODEL_ROOT
                    / data_model_id
                    / "generation"
                    / job_id
                )

                try:
                    with _execution_lease(
                        job_directory,
                        timeout=0.0,
                    ):
                        job = self._get_or_load_job(
                            data_model_id=data_model_id,
                            job_id=job_id,
                        )

                        if job is None or job.data_model_id != data_model_id:
                            return

                        if job.attempt_id != attempt_id:
                            print(
                                f"Ignoring stale generation task for job {job_id}: "
                                "attempt ID does not match persisted state.",
                                flush=True,
                            )
                            return

                        if job.status not in {
                            GenerationJobStatus.PREPARING,
                            GenerationJobStatus.RUNNING,
                        }:
                            return

                        snapshot = self._get_job_input_snapshot(
                            data_model_id=data_model_id,
                            job_id=job_id,
                        )
                        specification = snapshot.specification
                        self._validate_specification(specification)
                        self._validate_recovery_checkpoint(
                            data_model_id=data_model_id,
                            job=job,
                            specification=specification,
                        )

                        was_preparing = (
                            job.status == GenerationJobStatus.PREPARING
                        )

                        job.status = GenerationJobStatus.RUNNING
                        if job.lifecycle_phase != GenerationLifecyclePhase.FINALIZING:
                            job.lifecycle_phase = GenerationLifecyclePhase.GENERATING
                        job.error = None
                        self._job_store.save(job)
                        self._jobs[job.job_id] = job

                        if was_preparing:
                            self._event_broker.publish(
                                data_model_id=data_model_id,
                                job_id=job_id,
                                event_type=GenerationEventType.GENERATION_STARTED,
                                data=GenerationJobResponse.model_validate(
                                    job.model_dump(
                                        include=set(GenerationJobResponse.model_fields),
                                    )
                                ).model_dump(mode="json"),
                            )

                        self._execute_job_reserved(
                            data_model_id=data_model_id,
                            job_id=job_id,
                        )

                except FileLockTimeout:
                    # Another process owns the execution lease.
                    # Do not alter persisted job state.
                    return

            finally:
                if diagnostics_enabled:
                    self._event_broker.end_job_diagnostics(
                        data_model_id=data_model_id,
                        job_id=job_id,
                    )

                with self._worker_lock:
                    self._active_workers.discard(worker_key)
