"""ai_generation_overrides_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines user-overridable parameters for AI generation.

Responsibilities:
-----------------
- Represent the optional model thinking level.
- Represent optional sampling controls such as temperature and top-p.
- Represent the optional top-k sampling setting."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

class AIGenerationOverrides(BaseModel):
    """User-overridable generation parameters; infrastructure remains admin controlled."""
    model_config = ConfigDict(extra="forbid")
    thinking_level: Literal["low", "medium", "high"] | None = None
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    top_p: float | None = Field(default=None, ge=0.0, le=1.0)
    top_k: int | None = Field(default=None, ge=1, le=100)
