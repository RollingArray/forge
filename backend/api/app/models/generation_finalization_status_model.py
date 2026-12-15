"""generation_finalization_status_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines publication states for a generated entity's consolidated output.

Responsibilities:
-----------------
- Provide the shared finalization status enumeration.
- Represent output publication state in generation persistence.
- Keep finalization status values consistent across checkpoint models."""

from __future__ import annotations

from enum import StrEnum


class GenerationFinalizationStatus(StrEnum):
    """Publication state of an entity's consolidated output."""

    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMMITTED = "COMMITTED"
