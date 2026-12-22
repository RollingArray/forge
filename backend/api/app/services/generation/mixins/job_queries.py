"""Generation Job Queries

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides persisted lookup and query operations for generation jobs.

Responsibilities:
-----------------
- Load job records when they are not already available.
- Retrieve generation logs for a job.
- List generation jobs and retrieve individual job details.
- Load the persisted input snapshot for a generation job."""

from app.models.generation_model import GenerationJobResponse


class GenerationServiceJobQueriesMixin:
    """Provide persisted job lookup and query operations."""

    def _get_or_load_job(self, *, data_model_id: str, job_id: str) -> GenerationJobResponse | None:
        """Load the authoritative persisted job and refresh the local cache."""
        job = self._job_store.get(data_model_id=data_model_id, job_id=job_id)
        if job is None or job.data_model_id != data_model_id:
            self._jobs.pop(job_id, None)
            return None
        self._jobs[job_id] = job
        return job

    def get_generation_log(self, data_model_id: str, job_id: str):
        """Return durable generation history for an existing job."""
        job = self.get_job(data_model_id=data_model_id, job_id=job_id)
        if job is None or job.data_model_id != data_model_id:
            return None
        return self._generation_log_store.get(data_model_id=data_model_id, job_id=job_id)

    def list_jobs(self, data_model_id: str) -> list[GenerationJobResponse]:
        """Return persisted generation jobs for one data model."""
        jobs = self._job_store.list_for_data_model(data_model_id)
        for job in jobs:
            validation = self._validation_store.get(data_model_id=data_model_id, job_id=job.job_id)
            if validation is not None:
                job.validation = validation
            quality = self._quality_store.get(data_model_id=data_model_id, job_id=job.job_id)
            if quality is not None:
                job.quality = quality
        return jobs

    def get_job(self, data_model_id: str, job_id: str) -> GenerationJobResponse | None:
        """Return the authoritative persisted job with attached result data."""
        job = self._job_store.get(data_model_id=data_model_id, job_id=job_id)
        if job is None or job.data_model_id != data_model_id:
            self._jobs.pop(job_id, None)
            return None
        validation = self._validation_store.get(data_model_id=data_model_id, job_id=job_id)
        if validation is not None:
            job.validation = validation
        quality = self._quality_store.get(data_model_id=data_model_id, job_id=job_id)
        if quality is not None:
            job.quality = quality
        self._jobs[job_id] = job
        return job

    def _get_job_input_snapshot(self, *, data_model_id: str, job_id: str):
        """Return the immutable input snapshot for a generation job."""
        snapshot = self._input_snapshot_store.get(data_model_id=data_model_id, job_id=job_id)
        if snapshot is None:
            raise ValueError(f"Immutable generation input snapshot is missing for job '{job_id}'. The job cannot be started or resumed.")
        return snapshot
