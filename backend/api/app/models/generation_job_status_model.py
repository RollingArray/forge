"""generation_job_status_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines lifecycle states for a generation job.

Responsibilities:
-----------------
- Provide the shared generation job status enumeration.
- Represent job execution state across generation APIs and services.
- Keep lifecycle status values consistent throughout the application."""

from enum import StrEnum


class GenerationJobStatus(StrEnum):
    """Lifecycle state of a generation job."""
    PREPARING = "PREPARING"

    CREATED = "CREATED"
    PLANNING = "PLANNING"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    INTERRUPTED = "INTERRUPTED"
    COMPLETED = "COMPLETED"
    PARTIALLY_COMPLETED = "PARTIALLY_COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
