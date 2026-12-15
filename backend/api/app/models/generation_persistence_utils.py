"""generation_persistence_utils.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides shared validation helpers for generation persistence models.

Responsibilities:
-----------------
- Define reusable validation for artifact integrity values.
- Validate relative artifact paths and collision-safe path keys.
- Validate timezone-aware timestamps used in persisted records."""

from __future__ import annotations

from datetime import datetime
from pathlib import PurePosixPath
import unicodedata


_SHA256_PATTERN = r"(?i)^[0-9a-f]{64}$"


def _require_aware_datetime(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must include a timezone.")
    return value


def _validate_relative_artifact_path(value: str) -> str:
    """Require a normalized, portable relative POSIX artifact path."""

    if not value:
        raise ValueError("Artifact path must be non-empty.")

    if "\\" in value:
        raise ValueError("Artifact paths must use POSIX '/' separators.")

    if value.startswith("/"):
        raise ValueError("Artifact path must be relative.")

    if unicodedata.normalize("NFC", value) != value:
        raise ValueError("Artifact path must use Unicode NFC normalization.")

    parts = value.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(
            "Artifact path must be normalized and cannot traverse directories."
        )

    windows_reserved_names = {
        "CON", "PRN", "AUX", "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }

    for part in parts:
        if any(ord(character) < 32 for character in part):
            raise ValueError("Artifact path cannot contain control characters.")

        if any(character in '<>:"|?*' for character in part):
            raise ValueError("Artifact path contains a character unsupported on Windows.")

        if part.endswith((" ", ".")):
            raise ValueError(
                "Artifact path components cannot end with spaces or periods."
            )

        reserved_basename = part.split(".", 1)[0].upper()
        if reserved_basename in windows_reserved_names:
            raise ValueError(
                f"Artifact path contains a reserved Windows name: '{part}'."
            )

    path = PurePosixPath(value)
    if path.is_absolute() or path.as_posix() != value:
        raise ValueError(
            "Artifact path must be a normalized relative POSIX path."
        )

    return value


def _artifact_path_collision_key(value: str) -> str:
    """Return a key that detects aliases on common case-insensitive filesystems."""

    return unicodedata.normalize("NFC", value).casefold()
