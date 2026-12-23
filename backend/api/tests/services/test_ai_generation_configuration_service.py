"""
test_ai_generation_configuration_service.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Tests resolution and management of effective AI generation configuration.

Responsibilities:
------------------
- Verify system defaults when no overrides exist.
- Test merging of data-model overrides with administrator defaults.
- Verify reset behaviour and override validation.
"""

import pytest
from pydantic import ValidationError
from app.core.ai_settings import AIConfiguration
from app.models.ai_generation_configuration_model import AIGenerationOverrides
from app.repositories.json_ai_generation_configuration_repository import JsonAIGenerationConfigurationRepository
from app.services.ai.generation_configuration_service import AIGenerationConfigurationService

def defaults():
    return AIConfiguration(
        provider="ollama", base_url="http://localhost:11434", model="gpt-oss:20b",
        thinking_level="low", keep_alive="30m",
        capability_timeout_seconds=10.0, generation_timeout_seconds=300.0,
    )

def make_service(tmp_path):
    return AIGenerationConfigurationService(
        repository=JsonAIGenerationConfigurationRepository(tmp_path / "ai-config.json"),
        configuration_loader=defaults,
    )

def test_service_uses_system_defaults_without_overrides(tmp_path):
    resolved = make_service(tmp_path).resolve_configuration("model-1")
    assert resolved.provider == "ollama"
    assert resolved.model == "gpt-oss:20b"
    assert resolved.thinking_level == "low"
    assert resolved.temperature is None
    assert resolved.top_p is None

def test_service_merges_data_model_overrides(tmp_path):
    service = make_service(tmp_path)
    service.save_overrides(
        "model-1", "user-1",
        AIGenerationOverrides(thinking_level="medium", temperature=0.7, top_p=0.9),
    )
    resolved = service.resolve_configuration("model-1")
    assert resolved.thinking_level == "medium"
    assert resolved.temperature == 0.7
    assert resolved.top_p == 0.9
    assert resolved.base_url == "http://localhost:11434"
    assert resolved.generation_timeout_seconds == 300.0

def test_service_reset_restores_system_defaults(tmp_path):
    service = make_service(tmp_path)
    service.save_overrides("model-1", "user-1", AIGenerationOverrides(thinking_level="high"))
    assert service.reset_overrides("model-1") is True
    assert service.resolve_configuration("model-1").thinking_level == "low"

def test_override_validation_rejects_unsupported_values():
    with pytest.raises(ValidationError):
        AIGenerationOverrides(thinking_level="extreme")
    with pytest.raises(ValidationError):
        AIGenerationOverrides(temperature=2.1)
    with pytest.raises(ValidationError):
        AIGenerationOverrides(top_p=1.1)
