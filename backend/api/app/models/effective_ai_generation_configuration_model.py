"""Effective Ai Generation Configuration Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Resolved configuration ready for a future generation job.

Responsibilities:
-----------------
- Declare typed model fields: provider, base_url, model, thinking_level, keep_alive, capability_timeout_seconds, generation_timeout_seconds, temperature, top_p, top_k.
- Provide a structured representation for the relevant FORGE API or service workflow."""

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
