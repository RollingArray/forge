"""File: _semantic_support.py

Semantic Store Shared Dependencies

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide shared dependencies and contracts for semantic persistence.

Responsibilities:
-----------------
- Define semantic persistence integrity exceptions.
- Expose filesystem and serialization dependencies.
- Define the semantic schema version.
- Provide shared types for semantic store modules.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from app.constants.specification_vocabulary import (
    SEMANTIC_MODE_UNIQUE,
    SEMANTIC_MODE_VOCABULARY,
)
from app.repositories.file_persistence import (
    atomic_write_text,
    generation_file_lock,
)

SCHEMA_VERSION = "2.0"


class SemanticStoreIntegrityError(ValueError):
    """Raised when persisted semantic generation state is invalid."""


__all__ = [
    "Any",
    "Mapping",
    "Path",
    "SCHEMA_VERSION",
    "SEMANTIC_MODE_UNIQUE",
    "SEMANTIC_MODE_VOCABULARY",
    "SemanticStoreIntegrityError",
    "atomic_write_text",
    "generation_file_lock",
    "json",
    "re",
]
