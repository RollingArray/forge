"""generation_entity_status_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines lifecycle states for an entity within a generation job.

Responsibilities:
-----------------
- Provide the shared entity-level execution status enumeration.
- Represent the lifecycle state used by generation progress models.
- Keep entity status values consistent across generation responses."""

from enum import StrEnum


class GenerationEntityStatus(StrEnum):
    """Lifecycle state of one entity within a generation job."""

    NOT_STARTED = "NOT_STARTED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
