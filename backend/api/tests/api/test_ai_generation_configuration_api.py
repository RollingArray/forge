"""
test_ai_generation_configuration_api.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Tests the API behaviour for data-model AI generation configuration.

Responsibilities:
------------------
- Verify retrieval of effective defaults and saved overrides.
- Test configuration save and reset operations.
- Verify access control and invalid configuration handling.
"""

import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api import ai_generation_configuration as ai_configuration_api
from app.interfaces.auth_user import AuthUser
from app.models.ai_generation_configuration_model import AIGenerationOverrides
from app.services.ai_generation_configuration_service import AIGenerationConfigurationService


USER = AuthUser(
    user_id="test-user",
    email="test@example.com",
    display_name="Test User",
)
DATA_MODEL_ID = "ai-configuration-test-model"


class InMemoryConfigurationRepository:
    def __init__(self):
        self.records = {}
        self.save_calls = []

    def get_by_data_model_id(self, data_model_id):
        return self.records.get(data_model_id)

    def save(self, record):
        self.records[record.data_model_id] = record
        self.save_calls.append(record)
        return record

    def delete(self, data_model_id):
        return self.records.pop(data_model_id, None) is not None


def make_defaults():
    return SimpleNamespace(
        provider="ollama",
        base_url="http://localhost:11434",
        model="gpt-oss:20b",
        thinking_level="low",
        keep_alive="30m",
        capability_timeout_seconds=10.0,
        generation_timeout_seconds=300.0,
    )


def configure_api(monkeypatch, allowed_view=True, allowed_edit=True):
    repository = InMemoryConfigurationRepository()
    service = AIGenerationConfigurationService(
        repository=repository,
        configuration_loader=make_defaults,
    )
    access = SimpleNamespace(
        can_view=lambda **kwargs: allowed_view,
        can_edit=lambda **kwargs: allowed_edit,
    )
    monkeypatch.setattr(ai_configuration_api, "ai_generation_configuration_service", service)
    monkeypatch.setattr(ai_configuration_api, "data_model_access_service", access)
    return repository, service


def test_get_configuration_returns_effective_defaults_and_empty_overrides(monkeypatch):
    configure_api(monkeypatch)
    response = asyncio.run(
        ai_configuration_api.get_ai_generation_configuration(
            data_model_id=DATA_MODEL_ID,
            user=USER,
        )
    )
    assert response.effective.provider == "ollama"
    assert response.effective.model == "gpt-oss:20b"
    assert response.effective.thinking_level == "low"
    assert response.effective.temperature is None
    assert response.effective.top_p is None
    assert response.overrides == AIGenerationOverrides()


def test_get_configuration_returns_404_when_view_is_denied(monkeypatch):
    _, service = configure_api(monkeypatch, allowed_view=False)
    monkeypatch.setattr(
        service,
        "resolve_configuration",
        lambda **kwargs: pytest.fail("Must not read configuration when view is denied."),
    )
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            ai_configuration_api.get_ai_generation_configuration(
                data_model_id=DATA_MODEL_ID,
                user=USER,
            )
        )
    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Data model not found."


def test_save_configuration_persists_overrides_and_returns_effective_values(monkeypatch):
    repository, _ = configure_api(monkeypatch)
    request = AIGenerationOverrides(thinking_level="medium", temperature=0.4, top_p=0.9)
    response = asyncio.run(
        ai_configuration_api.save_ai_generation_configuration(
            data_model_id=DATA_MODEL_ID,
            request=request,
            user=USER,
        )
    )
    assert len(repository.save_calls) == 1
    saved = repository.save_calls[0]
    assert saved.data_model_id == DATA_MODEL_ID
    assert saved.updated_by_user_id == USER.user_id
    assert saved.overrides == request
    assert saved.updated_at.tzinfo is not None
    assert response.overrides == request
    assert response.effective.thinking_level == "medium"
    assert response.effective.temperature == 0.4
    assert response.effective.top_p == 0.9


def test_save_configuration_returns_404_when_edit_is_denied(monkeypatch):
    repository, _ = configure_api(monkeypatch, allowed_edit=False)
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            ai_configuration_api.save_ai_generation_configuration(
                data_model_id=DATA_MODEL_ID,
                request=AIGenerationOverrides(thinking_level="high"),
                user=USER,
            )
        )
    assert exc_info.value.status_code == 404
    assert repository.save_calls == []


def test_reset_configuration_removes_overrides_and_returns_defaults(monkeypatch):
    repository, service = configure_api(monkeypatch)
    service.save_overrides(
        data_model_id=DATA_MODEL_ID,
        updated_by_user_id=USER.user_id,
        overrides=AIGenerationOverrides(thinking_level="high", temperature=0.8),
    )
    response = asyncio.run(
        ai_configuration_api.reset_ai_generation_configuration(
            data_model_id=DATA_MODEL_ID,
            user=USER,
        )
    )
    assert DATA_MODEL_ID not in repository.records
    assert response.overrides == AIGenerationOverrides()
    assert response.effective.thinking_level == "low"
    assert response.effective.temperature is None


def test_reset_configuration_returns_404_when_edit_is_denied(monkeypatch):
    repository, _ = configure_api(monkeypatch, allowed_edit=False)
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            ai_configuration_api.reset_ai_generation_configuration(
                data_model_id=DATA_MODEL_ID,
                user=USER,
            )
        )
    assert exc_info.value.status_code == 404
    assert repository.records == {}


@pytest.mark.parametrize(
    "values",
    [
        {"thinking_level": "extreme"},
        {"temperature": -0.01},
        {"temperature": 2.01},
        {"top_p": -0.01},
        {"top_p": 1.01},
        {"unsupported_setting": True},
    ],
)
def test_configuration_override_model_rejects_invalid_values(values):
    with pytest.raises(ValidationError):
        AIGenerationOverrides(**values)
