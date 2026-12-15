"""ai_generation_configuration_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the API response for AI generation configuration.

Responsibilities:
-----------------
- Expose the effective generation configuration.
- Return the user-configurable override values.
- Provide a typed response for configuration retrieval."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai_generation_overrides_model import AIGenerationOverrides

from app.models.effective_ai_generation_configuration_model import EffectiveAIGenerationConfiguration

class AIGenerationConfigurationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    effective: EffectiveAIGenerationConfiguration
    overrides: AIGenerationOverrides
