"""
File: ai_capability_model.py
Title: AI Capability Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the API response describing the availability and configuration of FORGE AI.

Responsibilities:
-----------------
- Report whether AI capabilities are currently available.
- Identify the configured provider, execution mode, and model.
- Expose a descriptive capability status message to API consumers.
"""

from pydantic import BaseModel


class AICapabilityModel(BaseModel):
    """Represents the current availability of FORGE AI."""

    available: bool
    provider: str
    mode: str
    model: str | None
    message: str
