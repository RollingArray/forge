"""
File: ai_settings.py
Title: AI Configuration

Author:
-------
Ranjoy Sen

Purpose:
--------
Load and validate the configuration used by the FORGE AI provider.

Responsibilities:
-----------------
- Define the validated AI configuration schema.
- Load AI settings from the application configuration file.
- Reject unsupported configuration properties.
- Provide validated settings to AI provider integrations.
"""

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict


class AIConfiguration(BaseModel):
    """Configuration required by the FORGE AI provider."""

    model_config = ConfigDict(extra="forbid")

    provider: str
    base_url: str
    model: str
    thinking_level: str = "low"
    keep_alive: str = "30m"
    capability_timeout_seconds: float
    generation_timeout_seconds: float


def load_ai_configuration() -> AIConfiguration:
    """Load and validate the FORGE AI configuration."""

    configuration_path = (
        Path(__file__).resolve().parents[2]
        / "config"
        / "ai.json"
    )

    with configuration_path.open(
        "r",
        encoding="utf-8",
    ) as configuration_file:
        configuration = json.load(configuration_file)

    return AIConfiguration.model_validate(configuration)
