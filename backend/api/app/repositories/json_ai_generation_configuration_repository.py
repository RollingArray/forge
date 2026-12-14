"""
json_ai_generation_configuration_repository.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Persists data-model AI generation configuration using JSON files.

Responsibilities:
------------------
- Load and save configuration records independently for each data model.
- Provide safe deletion and persistence operations.
- Support migration from the legacy configuration store.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.interfaces.ai_generation_configuration_repository import (
    AIGenerationConfigurationRepository,
)
from app.models.ai_generation_configuration_model import (
    AIGenerationConfigurationRecord,
)
from app.services.generation_file_persistence import (
    atomic_write_text,
    generation_file_lock,
)


class JsonAIGenerationConfigurationRepository(
    AIGenerationConfigurationRepository
):
    """Persist each data model's AI generation overrides in its own directory."""

    FILE_NAME = "ai_generation_configuration.json"
    LEGACY_FILE_NAME = "data_model_ai_configurations.json"

    def __init__(
        self,
        data_directory: Path | None = None,
        legacy_file_path: Path | None = None,
    ) -> None:
        self._data_directory = (
            Path(data_directory)
            if data_directory is not None
            else Path(__file__).resolve().parents[2] / "data"
        )
        self._legacy_file_path = (
            Path(legacy_file_path)
            if legacy_file_path is not None
            else self._data_directory / self.LEGACY_FILE_NAME
        )

        self._migrate_legacy_store()

    @staticmethod
    def _validate_data_model_id(data_model_id: str) -> None:
        """Prevent a data-model ID from escaping the canonical data directory."""
        if (
            not data_model_id
            or data_model_id in {".", ".."}
            or "/" in data_model_id
            or "\\" in data_model_id
            or "\\x00" in data_model_id
        ):
            raise ValueError("Invalid data model ID for AI configuration storage.")

    def _configuration_path(self, data_model_id: str) -> Path:
        self._validate_data_model_id(data_model_id)
        return (
            self._data_directory
            / "data_model"
            / data_model_id
            / self.FILE_NAME
        )

    def get_by_data_model_id(
        self,
        data_model_id: str,
    ) -> AIGenerationConfigurationRecord | None:
        path = self._configuration_path(data_model_id)

        if not path.exists():
            return None

        with generation_file_lock(path):
            if not path.exists():
                return None

            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            return AIGenerationConfigurationRecord.model_validate(data)

    def save(
        self,
        record: AIGenerationConfigurationRecord,
    ) -> AIGenerationConfigurationRecord:
        path = self._configuration_path(record.data_model_id)

        with generation_file_lock(path):
            self._write_record(path, record)

        return record

    def delete(self, data_model_id: str) -> bool:
        path = self._configuration_path(data_model_id)

        if not path.exists():
            return False

        with generation_file_lock(path):
            if not path.exists():
                return False
            path.unlink()
            return True

    @staticmethod
    def _write_record(
        path: Path,
        record: AIGenerationConfigurationRecord,
    ) -> None:
        atomic_write_text(
            path,
            json.dumps(
                record.model_dump(mode="json"),
                indent=2,
                ensure_ascii=False,
            ) + "\n",
        )

    def _migrate_legacy_store(self) -> None:
        """Move legacy central records into their respective model directories."""
        legacy = self._legacy_file_path

        if not legacy.exists():
            return

        backup = legacy.with_name(legacy.name + ".migrated")

        with generation_file_lock(legacy):
            if not legacy.exists():
                return

            with legacy.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if (
                not isinstance(data, dict)
                or not isinstance(data.get("configurations"), list)
            ):
                raise ValueError("Invalid legacy AI generation configuration store.")

            records = [
                AIGenerationConfigurationRecord.model_validate(item)
                for item in data["configurations"]
            ]

            # Validate all IDs before writing any migrated records.
            for record in records:
                self._configuration_path(record.data_model_id)

            for record in records:
                destination = self._configuration_path(record.data_model_id)

                # Never overwrite a configuration already saved in the new layout.
                if destination.exists():
                    continue

                with generation_file_lock(destination):
                    if not destination.exists():
                        self._write_record(destination, record)

            # Retain the original central file as a migration backup.
            if not backup.exists():
                os.replace(legacy, backup)
