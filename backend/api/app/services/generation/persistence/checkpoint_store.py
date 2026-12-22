"""File: checkpoint_store.py

Checkpoint Store

Author:
-------
Ranjoy Sen

Purpose:
--------
Public facade for transactional generation checkpoint persistence.

Responsibilities:
-----------------
- Preserve the GenerationCheckpointStore public API.
- Compose focused checkpoint persistence mixins.
- Expose shared checkpoint identity utilities.
- Maintain existing checkpoint transition behavior.
"""
from __future__ import annotations

from .checkpoint_base import CheckpointBaseMixin
from .checkpoint_io import CheckpointIOMixin
from .checkpoint_artifacts import CheckpointArtifactMixin
from .checkpoint_chunks import CheckpointChunkMixin
from .checkpoint_attempts import CheckpointAttemptMixin
from .checkpoint_finalization import CheckpointFinalizationMixin


class GenerationCheckpointStore(
    CheckpointFinalizationMixin,
    CheckpointAttemptMixin,
    CheckpointChunkMixin,
    CheckpointArtifactMixin,
    CheckpointIOMixin,
    CheckpointBaseMixin,
):
    """Own all authoritative generation checkpoint state transitions."""
from ._checkpoint_support import (compute_specification_hash, utc_now)
