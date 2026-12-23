"""
ai_generation_configuration_service.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Resolves and manages effective AI generation configuration.

Responsibilities:
------------------
- Load administrator-controlled AI configuration defaults.
- Retrieve and persist data-model-level user overrides.
- Merge defaults and overrides into the effective generation configuration.
"""

from datetime import datetime, timezone
from typing import Callable
from app.core.ai_settings import AIConfiguration, load_ai_configuration
from app.interfaces.ai_generation_configuration_repository import AIGenerationConfigurationRepository
from app.models.ai_generation_configuration_model import (
    AIGenerationConfigurationRecord, AIGenerationOverrides, EffectiveAIGenerationConfiguration,
)
from app.repositories.json_ai_generation_configuration_repository import JsonAIGenerationConfigurationRepository

class AIGenerationConfigurationService:
    """Merge administrator defaults with data-model-level overrides."""
    def __init__(
        self,
        repository: AIGenerationConfigurationRepository | None = None,
        configuration_loader: Callable[[], AIConfiguration] | None = None,
    ) -> None:
        self._repository = repository or JsonAIGenerationConfigurationRepository()
        self._configuration_loader = configuration_loader or load_ai_configuration

    def get_overrides(self, data_model_id: str) -> AIGenerationOverrides:
        record = self._repository.get_by_data_model_id(data_model_id)
        return record.overrides if record is not None else AIGenerationOverrides()

    def resolve_configuration(self, data_model_id: str) -> EffectiveAIGenerationConfiguration:
        defaults = self._configuration_loader()
        overrides = self.get_overrides(data_model_id)
        return EffectiveAIGenerationConfiguration(
            provider=defaults.provider,
            base_url=defaults.base_url,
            model=defaults.model,
            thinking_level=overrides.thinking_level or defaults.thinking_level,
            keep_alive=defaults.keep_alive,
            capability_timeout_seconds=defaults.capability_timeout_seconds,
            generation_timeout_seconds=defaults.generation_timeout_seconds,
            temperature=overrides.temperature,
            top_p=overrides.top_p,
            top_k=overrides.top_k,
        )

    def save_overrides(
        self, data_model_id: str, updated_by_user_id: str, overrides: AIGenerationOverrides
    ) -> AIGenerationConfigurationRecord:
        record = AIGenerationConfigurationRecord(
            data_model_id=data_model_id,
            updated_by_user_id=updated_by_user_id,
            updated_at=datetime.now(timezone.utc),
            overrides=overrides,
        )
        return self._repository.save(record)

    def reset_overrides(self, data_model_id: str) -> bool:
        return self._repository.delete(data_model_id)
