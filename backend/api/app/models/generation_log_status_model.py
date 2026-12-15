"""generation_log_status_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines status values used by generation activity entries.

Responsibilities:
-----------------
- Provide the shared generation log status enumeration.
- Represent the outcome of a recorded generation activity.
- Keep activity status values consistent across log models."""

from enum import StrEnum


class GenerationLogStatus(StrEnum):
    STARTED = "STARTED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
