"""generation_lifecycle_phase_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines durable execution phases for a generation job.

Responsibilities:
-----------------
- Provide the shared generation lifecycle phase enumeration.
- Represent the durable phase of worker execution.
- Support consistent lifecycle tracking across generation services."""

from enum import StrEnum


class GenerationLifecyclePhase(StrEnum):
    """Durable phase of generation job execution."""

    PREPARING = "PREPARING"
    GENERATING = "GENERATING"
    FINALIZING = "FINALIZING"
