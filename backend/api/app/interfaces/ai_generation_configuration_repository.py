"""
ai_generation_configuration_repository.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the repository contract for data-model AI generation configuration.

Responsibilities:
------------------
- Specify retrieval of configuration by data model identifier.
- Define persistence of configuration records.
- Define deletion of data-model configuration overrides.
"""

from typing import Protocol
from app.models.ai_generation_configuration_model import AIGenerationConfigurationRecord

class AIGenerationConfigurationRepository(Protocol):
    def get_by_data_model_id(self, data_model_id: str) -> AIGenerationConfigurationRecord | None: ...
    def save(self, record: AIGenerationConfigurationRecord) -> AIGenerationConfigurationRecord: ...
    def delete(self, data_model_id: str) -> bool: ...
