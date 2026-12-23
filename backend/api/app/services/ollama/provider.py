"""
ollama_ai_provider.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements the FORGE AI provider integration using a local Ollama service.

Responsibilities:
------------------
- Send configured prompts and generation requests to Ollama.
- Support AI-assisted specification, entity, field, and identity workflows.
- Handle semantic generation, provider responses, and request failures.
"""

from __future__ import annotations

import json
from time import perf_counter
from urllib.error import URLError
from urllib.request import Request, urlopen

from app.core.ai_settings import AIConfiguration
from app.prompts.field_proposal_prompt import FIELD_PROPOSAL_SYSTEM_PROMPT
from app.prompts.semantic_prompt import (
    SEMANTIC_GENERATION_SYSTEM_PROMPT,
    SEMANTIC_PREVIEW_SYSTEM_PROMPT,
)
from app.interfaces.ai_provider import (
    AIConstraintProposal,
    AIForeignKeyProposal,
    AIFieldProposal,
    AIIdentityProposal,
    AIRelationshipProposal,
    AISemanticPreview,
    AIProvider,
)


from app.services.ollama.status import OllamaStatusMixin
from app.services.ollama.semantic_preview import SemanticPreviewMixin


from app.services.ollama.semantic_generation import SemanticGenerationMixin
from app.services.ollama.constraint_proposals import ConstraintProposalMixin
from app.services.ollama.foreign_key_proposals import ForeignKeyProposalMixin
from app.services.ollama.identity_proposals import IdentityProposalMixin
from app.services.ollama.relationship_proposals import RelationshipProposalMixin
from app.services.ollama.prompt_refinement import PromptRefinementMixin
from app.services.ollama.field_proposals import FieldProposalMixin
from app.services.ollama.whole_specification import WholeSpecificationMixin
from app.services.ollama.entity_proposals import EntityProposalMixin
from app.services.ollama.data_model_proposals import DataModelProposalMixin
from app.services.ollama.semantic_generation_support import (
    request_semantic_values,
)


class OllamaAIProvider(OllamaStatusMixin, EntityProposalMixin, DataModelProposalMixin, WholeSpecificationMixin, FieldProposalMixin, PromptRefinementMixin, RelationshipProposalMixin, SemanticPreviewMixin, SemanticGenerationMixin, IdentityProposalMixin, ConstraintProposalMixin, ForeignKeyProposalMixin, AIProvider):
    """Provides FORGE AI capabilities through Ollama."""

    def __init__(
        self,
        configuration: AIConfiguration,
        *,
        temperature: float | None = None,
        top_p: float | None = None,
        top_k: int | None = None,
    ) -> None:
        self._base_url = configuration.base_url.rstrip("/")
        self._model = configuration.model
        self._thinking_level = configuration.thinking_level
        self._keep_alive = configuration.keep_alive
        self._temperature = temperature
        self._top_p = top_p
        self._top_k = top_k
        self._capability_timeout_seconds = configuration.capability_timeout_seconds
        self._generation_timeout_seconds = configuration.generation_timeout_seconds
    def _request_chat(
        self,
        request_payload: dict,
        operation: str,
    ) -> dict:
        """Send a chat request through the provider-owned HTTP boundary."""

        request = Request(
            f"{self._base_url}/api/chat",
            data=json.dumps(request_payload).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=self._generation_timeout_seconds,
            ) as response:
                return json.loads(response.read().decode("utf-8"))
        except (OSError, URLError) as exc:
            raise RuntimeError(
                "FORGE AI could not reach the configured Ollama provider."
            ) from exc



    def _request_prompt_refinement(
        self,
        request_payload: dict[str, object],
    ) -> dict[str, object]:
        """Send a prompt refinement request through provider-owned transport."""

        request = Request(
            f"{self._base_url}/api/chat",
            data=json.dumps(request_payload).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=self._generation_timeout_seconds,
            ) as response:
                return json.loads(response.read().decode("utf-8"))
        except (OSError, URLError) as exc:
            raise RuntimeError(
                "FORGE AI could not reach the configured Ollama provider."
            ) from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise RuntimeError(
                "FORGE AI returned an invalid provider response."
            ) from exc

    def _request_relationship_proposal(
        self,
        request_payload: dict[str, object],
    ) -> dict[str, object]:
        """Send a relationship proposal request to the configured Ollama service."""

        provider_request = Request(
            f"{self._base_url}/api/chat",
            data=json.dumps(request_payload).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(
                provider_request,
                timeout=self._generation_timeout_seconds,
            ) as response:
                return json.loads(response.read().decode("utf-8"))
        except (OSError, URLError) as exc:
            raise RuntimeError(
                "FORGE AI could not reach the configured Ollama provider.",
            ) from exc




    def _request_whole_specification(self, request_payload: dict) -> dict:
        request = Request(
            f"{self._base_url}/api/chat",
            data=json.dumps(request_payload).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=self._generation_timeout_seconds,
            ) as response:
                return json.loads(response.read().decode("utf-8"))
        except (OSError, URLError) as exc:
            import logging
            logging.getLogger(__name__).exception(
                "Ollama specification-authoring request failed."
            )
            raise RuntimeError(
                "FORGE AI could not reach the configured Ollama provider.",
            ) from exc






    def _request_field_proposal(self, request_payload):
        request = Request(f'{self._base_url}/api/chat', data=json.dumps(request_payload).encode('utf-8'), headers={'Accept': 'application/json', 'Content-Type': 'application/json'}, method='POST')
        try:
            with urlopen(request, timeout=self._generation_timeout_seconds) as response:
                payload = json.loads(response.read().decode('utf-8'))
        except (OSError, URLError) as exc:
            raise RuntimeError('FORGE AI could not reach the configured Ollama provider.') from exc
        return payload






    def _request_semantic_values(
        self,
        request_payload: dict[str, object],
    ) -> tuple[list[str], float]:
        """Execute semantic generation through provider-owned transport."""

        return request_semantic_values(
            self._base_url,
            self._generation_timeout_seconds,
            request_payload,
            Request,
            urlopen,
            perf_counter,
        )

    def _request_identity_proposal(
        self,
        request_payload: dict[str, object],
    ) -> dict[str, object]:
        """Execute an identity proposal request using provider transport."""

        provider_request = Request(
            f"{self._base_url}/api/chat",
            data=json.dumps(request_payload).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        with urlopen(
            provider_request,
            timeout=self._generation_timeout_seconds,
        ) as response:
            return json.loads(response.read().decode("utf-8"))


    def _request_constraint_proposal(
        self,
        request_payload: dict[str, object],
    ) -> dict[str, object]:
        """Execute a constraint proposal request using provider transport."""

        provider_request = Request(
            f"{self._base_url}/api/chat",
            data=json.dumps(request_payload).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        with urlopen(
            provider_request,
            timeout=self._generation_timeout_seconds,
        ) as response:
            return json.loads(response.read().decode("utf-8"))


    def _request_foreign_key_proposal(
        self,
        request_payload: dict[str, object],
    ) -> dict[str, object]:
        """Execute a foreign-key proposal request using provider transport."""

        provider_request = Request(
            f"{self._base_url}/api/chat",
            data=json.dumps(request_payload).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        with urlopen(
            provider_request,
            timeout=self._generation_timeout_seconds,
        ) as response:
            return json.loads(response.read().decode("utf-8"))
