"""File: _checkpoint_support.py

 Checkpoint Support

Author:
-------
Ranjoy Sen

Purpose:
--------
Shared checkpoint persistence dependencies and utilities.

Responsibilities:
-----------------
- Provide persistence models and exception dependencies.
- Provide filesystem locking and atomic-write dependencies.
- Define checkpoint schema version and timestamp utilities.
- Compute deterministic specification identity hashes.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.models.generation_persistence import (
    GenerationArtifactEvidence,
    GenerationCheckpointManifest,
    GenerationChunkEvidence,
    GenerationEntityCheckpoint,
    GenerationFinalization,
    GenerationFinalizationStatus,
)
from app.repositories.file_persistence import (
    atomic_write_text,
    generation_file_lock,
)
from app.services.generation.persistence.errors import (
    ArtifactIntegrityError,
    CheckpointCorruptError,
    CheckpointIdentityMismatchError,
    CheckpointValidationError,
    PersistenceOperationError,
)


CHECKPOINT_SCHEMA_VERSION = 2


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def compute_specification_hash(
    specification: dict[str, Any],
) -> str:
    """Compute the deterministic identity of a FORGE specification."""

    payload = json.dumps(
        specification,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    return hashlib.sha256(payload).hexdigest()
