"""File: json_specification_repository.py

JSON Specification Repository

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide JSON-backed persistence and revision control for specifications.

Responsibilities:
-----------------
- Create or retrieve specification records.
- Save and read specification content.
- Manage specification revisions and transactions.
- Detect revision conflicts during conditional saves.
- Delete persisted specifications.
"""

from __future__ import annotations

import json
import hashlib
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from app.core.data_paths import DATA_ROOT
from app.repositories.file_lock import file_lock_transaction

FORGE_VERSION = "1.0.0"
FORGE_VOCABULARY_VERSION = "1.0"


class SpecificationRevisionConflict(Exception):
    """Raised when a specification changed after it was reviewed."""


class JsonSpecificationRepository:
    """Persist one canonical FORGE specification per Data Model."""

    def __init__(self) -> None:
        self._data_directory = (
            DATA_ROOT
        )

    def get_or_create(
        self,
        data_model_id: str,
        model_name: str,
        model_description: str,
    ) -> dict[str, Any]:
        """Return the canonical specification for a Data Model."""

        specification_path = self._specification_path(data_model_id)

        with self.transaction(data_model_id):
            if specification_path.exists():
                return self._read(specification_path)

            specification = self._create_empty_specification(
                model_name=model_name,
                model_description=model_description,
            )

            self._write(
                specification_path,
                specification,
            )

            return specification

    def save(
        self,
        data_model_id: str,
        specification: dict[str, Any],
    ) -> dict[str, Any]:
        """Persist the canonical specification."""

        specification_path = self._specification_path(data_model_id)

        with self.transaction(data_model_id):
            self._write(
                specification_path,
                specification,
            )

        return specification

    @contextmanager
    def transaction(self, data_model_id: str) -> Iterator[None]:
        """Serialize operations across threads, instances, and processes."""

        lock_path = (
            self._data_directory
            / ".locks"
            / f"{data_model_id}.lock"
        )

        with file_lock_transaction(lock_path):
            yield

    @staticmethod
    def revision(specification: dict[str, Any]) -> str:
        """Return a stable SHA-256 revision for a specification."""

        canonical = json.dumps(
            specification,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def read(self, data_model_id: str) -> dict[str, Any] | None:
        """Read without creating a missing specification."""

        specification_path = self._specification_path(data_model_id)
        with self.transaction(data_model_id):
            if not specification_path.exists():
                return None
            return self._read(specification_path)

    def delete(self, data_model_id: str) -> bool:
        """Remove a specification created for a model being rolled back.

        Only the canonical specification and its temporary write file are
        removed. Other files in the model directory are never recursively
        deleted.
        """
        specification_path = self._specification_path(data_model_id)
        temporary_path = specification_path.with_suffix(".tmp")

        with self.transaction(data_model_id):
            existed = specification_path.exists() or temporary_path.exists()

            specification_path.unlink(missing_ok=True)
            temporary_path.unlink(missing_ok=True)

            try:
                specification_path.parent.rmdir()
            except OSError:
                # Preserve any unrelated files in the directory.
                pass

        return existed

    def save_if_revision(
        self,
        data_model_id: str,
        expected_revision: str,
        specification: dict[str, Any],
        missing_specification: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Atomically compare the current revision and persist the candidate."""

        specification_path = self._specification_path(data_model_id)

        with self.transaction(data_model_id):
            if specification_path.exists():
                current = self._read(specification_path)
            else:
                current = missing_specification

            current_revision = (
                self.revision(current)
                if current is not None
                else None
            )

            if current_revision != expected_revision:
                raise SpecificationRevisionConflict(
                    "The specification changed after preview. "
                    "Refresh the preview before applying the import."
                )

            self._write(specification_path, specification)
            return specification

    def _specification_path(
        self,
        data_model_id: str,
    ) -> Path:
        """Return the canonical specification path for a Data Model."""

        return (
            self._data_directory
            / "data_model"
            / data_model_id
            / "specification.json"
        )

    @staticmethod
    def _create_empty_specification(
        model_name: str,
        model_description: str,
    ) -> dict[str, Any]:
        """Create the canonical empty FORGE authoring model."""

        return {
            "version": FORGE_VERSION,
            "vocabulary_version": FORGE_VOCABULARY_VERSION,
            "model": {
                "name": model_name,
                "description": model_description,
            },
            "generation": {
                "seed": 42,
                "scenario": "NORMAL",
            },
            "entities": [],
            "relationships": [],
            "foreign_keys": [],
            "constraints": [],
            "dependencies": [],
            "statistical_behavior": [],
            "scenarios": [],
        }

    @staticmethod
    def _read(
        path: Path,
    ) -> dict[str, Any]:
        """Read a JSON specification."""

        with path.open(
            "r",
            encoding="utf-8",
        ) as file:
            specification = json.load(file)

        if not isinstance(specification, dict):
            raise ValueError(
                f"FORGE specification root must be an object: {path}"
            )

        return specification

    @staticmethod
    def _write(
        path: Path,
        specification: dict[str, Any],
    ) -> None:
        """Write a specification atomically."""

        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        temporary_path = path.with_suffix(".tmp")

        with temporary_path.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                specification,
                file,
                indent=2,
            )
            file.write("\n")

        temporary_path.replace(path)
