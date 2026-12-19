"""Ollama Provider Status

Author:
-------
Ranjoy Sen

Purpose:
--------
Checks Ollama availability and the models installed on the configured provider.

Responsibilities:
-----------------
- Retrieve Ollama provider status.
- Check provider availability through its HTTP endpoint.
- Retrieve the installed model list.
- Normalize provider status into the AI provider status contract."""

from __future__ import annotations

import json
from urllib.error import URLError
from urllib.request import Request

from app.interfaces.ai_provider import AIProviderStatus


class OllamaStatusMixin:
    """Provides Ollama availability and installed-model checks."""

    def get_status(self) -> AIProviderStatus:
        """Return the current Ollama availability status."""

        try:
            models = self._get_models()
        except (OSError, URLError):
            return AIProviderStatus(
                available=False,
                provider="ollama",
                mode="offline",
                model=self._model,
                message="FORGE AI is currently unavailable.",
            )

        installed_models = {
            model.get("name")
            for model in models
            if model.get("name")
        }

        if self._model not in installed_models:
            return AIProviderStatus(
                available=False,
                provider="ollama",
                mode="offline",
                model=self._model,
                message=(
                    f"FORGE AI model '{self._model}' is not available."
                ),
            )

        return AIProviderStatus(
            available=True,
            provider="ollama",
            mode="offline",
            model=self._model,
            message="FORGE AI is available.",
        )

    def _get_models(self) -> list[dict[str, object]]:
        """Retrieve models currently available from Ollama."""

        from app.services.ollama_ai_provider import urlopen

        request = Request(
            f"{self._base_url}/api/tags",
            headers={"Accept": "application/json"},
            method="GET",
        )

        with urlopen(
            request,
            timeout=self._capability_timeout_seconds,
        ) as response:
            payload = json.loads(
                response.read().decode("utf-8"),
            )

        return payload.get("models", [])
