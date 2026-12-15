"""ai_generation_configuration_record_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the persisted record of AI generation configuration overrides.

Responsibilities:
-----------------
- Associate configuration overrides with a data model.
- Record the user who last updated the configuration.
- Capture the update timestamp and override values."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai_generation_overrides_model import AIGenerationOverrides

class AIGenerationConfigurationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data_model_id: str = Field(min_length=1)
    updated_by_user_id: str = Field(min_length=1)
    updated_at: datetime
    overrides: AIGenerationOverrides
