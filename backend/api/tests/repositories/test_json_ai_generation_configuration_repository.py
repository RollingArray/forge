"""
test_json_ai_generation_configuration_repository.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Tests JSON persistence for data-model AI generation configuration.

Responsibilities:
------------------
- Verify configuration creation, retrieval, replacement, and deletion.
- Test isolation between data models.
- Verify legacy migration and invalid data handling.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.models.ai_generation_configuration_model import (
    AIGenerationConfigurationRecord,
    AIGenerationOverrides,
)
from app.repositories.json_ai_generation_configuration_repository import (
    JsonAIGenerationConfigurationRepository,
)


def make_record(model_id: str, level: str = "medium"):
    return AIGenerationConfigurationRecord(
        data_model_id=model_id,
        updated_by_user_id="user-1",
        updated_at=datetime.now(timezone.utc),
        overrides=AIGenerationOverrides(thinking_level=level),
    )


def make_repository(tmp_path: Path):
    return JsonAIGenerationConfigurationRepository(data_directory=tmp_path)


def test_repository_does_not_create_configuration_for_missing_model(tmp_path):
    repository = make_repository(tmp_path)

    assert repository.get_by_data_model_id("model-1") is None
    assert not (
        tmp_path / "data_model" / "model-1"
        / "ai_generation_configuration.json"
    ).exists()


def test_repository_saves_configuration_in_model_directory(tmp_path):
    repository = make_repository(tmp_path)
    record = make_record("model-1")

    assert repository.save(record) == record

    path = (
        tmp_path / "data_model" / "model-1"
        / "ai_generation_configuration.json"
    )
    assert path.exists()
    assert repository.get_by_data_model_id("model-1") == record


def test_repository_replaces_existing_configuration(tmp_path):
    repository = make_repository(tmp_path)
    repository.save(make_record("model-1", "low"))
    repository.save(make_record("model-1", "high"))

    assert (
        repository.get_by_data_model_id("model-1")
        .overrides.thinking_level
        == "high"
    )


def test_repository_keeps_data_models_isolated(tmp_path):
    repository = make_repository(tmp_path)
    repository.save(make_record("model-1", "low"))
    repository.save(make_record("model-2", "high"))

    assert repository.get_by_data_model_id("model-1").overrides.thinking_level == "low"
    assert repository.get_by_data_model_id("model-2").overrides.thinking_level == "high"


def test_repository_deletes_only_requested_model_configuration(tmp_path):
    repository = make_repository(tmp_path)
    repository.save(make_record("model-1"))
    repository.save(make_record("model-2"))

    assert repository.delete("model-1") is True
    assert repository.get_by_data_model_id("model-1") is None
    assert repository.get_by_data_model_id("model-2") is not None
    assert repository.delete("model-1") is False


def test_repository_migrates_legacy_records_and_retains_backup(tmp_path):
    legacy = tmp_path / "data_model_ai_configurations.json"
    record = make_record("model-1", "low")

    legacy.write_text(
        json.dumps({"configurations": [record.model_dump(mode="json")]}),
        encoding="utf-8",
    )

    repository = JsonAIGenerationConfigurationRepository(
        data_directory=tmp_path,
    )

    assert repository.get_by_data_model_id("model-1") == record
    assert not legacy.exists()
    assert legacy.with_name(legacy.name + ".migrated").exists()


def test_migration_does_not_overwrite_existing_model_configuration(tmp_path):
    legacy = tmp_path / "data_model_ai_configurations.json"
    existing = make_record("model-1", "high")
    old = make_record("model-1", "low")

    destination = (
        tmp_path / "data_model" / "model-1"
        / "ai_generation_configuration.json"
    )
    destination.parent.mkdir(parents=True)
    destination.write_text(
        json.dumps(existing.model_dump(mode="json")),
        encoding="utf-8",
    )
    legacy.write_text(
        json.dumps({"configurations": [old.model_dump(mode="json")]}),
        encoding="utf-8",
    )

    repository = JsonAIGenerationConfigurationRepository(
        data_directory=tmp_path,
    )

    assert repository.get_by_data_model_id("model-1") == existing


def test_repository_rejects_path_traversal(tmp_path):
    repository = make_repository(tmp_path)

    with pytest.raises(ValueError, match="Invalid data model ID"):
        repository.get_by_data_model_id("../outside")


def test_repository_rejects_invalid_legacy_store(tmp_path):
    legacy = tmp_path / "data_model_ai_configurations.json"
    legacy.write_text('{"invalid": []}', encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid legacy"):
        JsonAIGenerationConfigurationRepository(data_directory=tmp_path)
