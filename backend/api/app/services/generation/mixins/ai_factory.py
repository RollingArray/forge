"""Generation Service AI Factory

Author:
-------
Ranjoy Sen

Purpose:
--------
Creates AI service instances for generation jobs using the configured provider.

Responsibilities:
-----------------
- Load the active AI configuration.
- Construct the configured Ollama provider.
- Create and return the AI service used by a generation job."""

from __future__ import annotations

"""AI service construction for generation jobs."""

from app.services.ai_service import AIService
from app.core.ai_settings import AIConfiguration, load_ai_configuration
from app.services.ollama_ai_provider import OllamaAIProvider


class GenerationServiceAIFactoryMixin:
    def _get_job_ai_service(self, job: GenerationJobRecord) -> AIService | None:
            """Build an isolated AI service from this job's immutable snapshot."""
            if self._ai_generation_configuration_service is None:
                return self._ai_service

            snapshot = job.ai_generation_configuration
            if snapshot is None:
                configuration = load_ai_configuration()
                temperature = None
                top_p = None
                top_k = None
            else:
                if snapshot.provider.strip().lower() != "ollama":
                    raise RuntimeError(
                        f"Unsupported AI provider for generation: {snapshot.provider!r}."
                    )
                configuration = AIConfiguration(
                    provider=snapshot.provider,
                    base_url=snapshot.base_url,
                    model=snapshot.model,
                    thinking_level=snapshot.thinking_level,
                    keep_alive=snapshot.keep_alive,
                    capability_timeout_seconds=snapshot.capability_timeout_seconds,
                    generation_timeout_seconds=snapshot.generation_timeout_seconds,
                )
                temperature = snapshot.temperature
                top_p = snapshot.top_p
                top_k = snapshot.top_k

            return AIService(provider=OllamaAIProvider(
                configuration=configuration,
                temperature=temperature,
                top_p=top_p,
                top_k=top_k,
            ))
