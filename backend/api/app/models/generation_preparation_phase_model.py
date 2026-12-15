"""generation_preparation_phase_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines durable preparation progress states before worker execution.

Responsibilities:
-----------------
- Provide the shared generation preparation phase enumeration.
- Represent preparation progress before generation begins.
- Keep preparation phase values consistent across job records."""

from enum import StrEnum


class GenerationPreparationPhase(StrEnum):
    """Durable preparation progress before worker execution."""

    CHECKPOINT_PENDING = "CHECKPOINT_PENDING"
    CHECKPOINT_READY = "CHECKPOINT_READY"
