"""
ai_generation_configuration_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the data structures for AI generation overrides and effective configuration.

Responsibilities:
------------------
- Validate user-configurable generation parameters.
- Represent persisted configuration records and update metadata.
- Represent effective configuration resolved from system defaults and overrides.
"""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class AIGenerationOverrides(BaseModel):
    """User-overridable generation parameters; infrastructure remains admin controlled."""
    model_config = ConfigDict(extra="forbid")
    thinking_level: Literal["low", "medium", "high"] | None = None
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    top_p: float | None = Field(default=None, ge=0.0, le=1.0)
    top_k: int | None = Field(default=None, ge=1, le=100)

class AIGenerationConfigurationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data_model_id: str = Field(min_length=1)
    updated_by_user_id: str = Field(min_length=1)
    updated_at: datetime
    overrides: AIGenerationOverrides

class EffectiveAIGenerationConfiguration(BaseModel):
    """Resolved configuration ready for a future generation job."""
    model_config = ConfigDict(extra="forbid")
    provider: str
    base_url: str
    model: str
    thinking_level: str
    keep_alive: str
    capability_timeout_seconds: float
    generation_timeout_seconds: float
    temperature: float | None = None
    top_p: float | None = None
    top_k: int | None = None



class AIGenerationConfigurationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    effective: EffectiveAIGenerationConfiguration
    overrides: AIGenerationOverrides
