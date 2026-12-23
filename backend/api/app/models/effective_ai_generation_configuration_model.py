"""
File: effective_ai_generation_configuration_model.py
Title: Effective AI Generation Configuration Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent the resolved AI configuration used by a generation job.

Responsibilities:
-----------------
- Identify the selected provider, endpoint, and model.
- Represent the configured thinking level and keep-alive duration.
- Expose capability discovery and generation timeout settings.
- Carry optional temperature, top-p, and top-k sampling parameters.
- Reject unexpected configuration properties.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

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
