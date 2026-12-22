"""Generation Job Controls

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements persisted pause and cancellation operations for generation jobs.

Responsibilities:
-----------------
- Create durable job-control requests.
- Request generation job pauses.
- Request generation job cancellation.
- Coordinate control requests with the current job lifecycle state."""

from app.models.generation_model import (
    GenerationJobResponse,
    GenerationJobStatus,
    GenerationLifecyclePhase,
)
from app.services.generation.persistence.job_control_store import (
    GenerationJobControlRequest,
)


class GenerationServiceJobControlsMixin:
    """Manage persisted pause and cancellation requests."""

    def _request_job_control_impl(
        self,
        *,
        data_model_id: str,
        job_id: str,
        control_request: GenerationJobControlRequest,
        _transition_lock_factory,
    ) -> GenerationJobResponse:
        """Persist a control request against an authoritative lifecycle state."""

        job_path = self._job_store._job_path(data_model_id, job_id)
        job_directory = job_path.parent

        with _transition_lock_factory(job_directory):
            job = self._job_store.get(
                data_model_id=data_model_id,
                job_id=job_id,
            )

            if job is None or job.data_model_id != data_model_id:
                raise ValueError("Generation job not found.")

            if (
                job.status != GenerationJobStatus.RUNNING
                or job.lifecycle_phase
                != GenerationLifecyclePhase.GENERATING
            ):
                phase = (
                    job.lifecycle_phase.value
                    if job.lifecycle_phase is not None
                    else "UNKNOWN"
                )
                raise ValueError(
                    f"Cannot request {control_request.value.lower()} for "
                    f"job in {job.status.value}/{phase} state. "
                    "Only RUNNING jobs accept controls."
                )

            self._control_store.request(
                data_model_id,
                job_id,
                control_request,
            )

            self._jobs[job.job_id] = job
            return job

    def pause_job(
        self,
        *,
        data_model_id: str,
        job_id: str,
    ) -> GenerationJobResponse:
        """Request a pause at the next committed chunk boundary."""

        return self._request_job_control(
            data_model_id=data_model_id,
            job_id=job_id,
            control_request=GenerationJobControlRequest.PAUSE,
        )

    def cancel_job(
        self,
        *,
        data_model_id: str,
        job_id: str,
    ) -> GenerationJobResponse:
        """Request cancellation at the next committed chunk boundary."""

        return self._request_job_control(
            data_model_id=data_model_id,
            job_id=job_id,
            control_request=GenerationJobControlRequest.CANCEL,
        )
