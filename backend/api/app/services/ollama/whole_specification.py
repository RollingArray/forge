"""Ollama Whole Specification Proposals

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements whole-specification proposal generation using the Ollama provider.

Responsibilities:
-----------------
- Build whole-specification requests using the authoring system prompt.
- Send the request through the provider capability.
- Delegate response parsing and normalization to the response helper.
- Return the normalized AI whole-specification proposal."""

from __future__ import annotations

import json

from app.interfaces.ai_provider import AIWholeSpecificationProposal
from app.prompts.specification_authoring_prompt import (
    SPECIFICATION_AUTHORING_SYSTEM_PROMPT,
)
from app.services.ollama.whole_specification_response import (
    parse_whole_specification_response,
)


class WholeSpecificationMixin:
    def propose_whole_specification(
        self,
        prompt: str,
        canonical_version: str,
        vocabulary_version: str,
    ) -> AIWholeSpecificationProposal:
        """Propose a canonical specification without persisting it."""

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Specification authoring request must not be empty.")
        if not canonical_version.strip() or not vocabulary_version.strip():
            raise ValueError("Canonical specification versions are required.")

        request_context = {
            "canonical_version": canonical_version,
            "vocabulary_version": vocabulary_version,
            "user_input": prompt.strip(),
        }
        request_payload = {
            "model": self._model,
            "think": "low",
            "messages": [
                {
                    "role": "system",
                    "content": SPECIFICATION_AUTHORING_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": json.dumps(request_context, ensure_ascii=False),
                },
            ],
            "stream": False,
            "options": {
                "temperature": 0,
                "top_p": 1,
                "seed": 42,
            },
            "format": {
                "type": "object",
                "properties": {
                    "message": {"type": "string"},
                    "specification": {
                        "type": "object",
                        "properties": {
                            "foreign_keys": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "name": {"type": "string"},
                                        "source": {
                                            "type": "object",
                                            "properties": {
                                                "entity": {"type": "string"},
                                                "fields": {
                                                    "type": "array",
                                                    "items": {"type": "string"},
                                                },
                                            },
                                            "required": ["entity", "fields"],
                                            "additionalProperties": False,
                                        },
                                        "target": {
                                            "type": "object",
                                            "properties": {
                                                "entity": {"type": "string"},
                                                "fields": {
                                                    "type": "array",
                                                    "items": {"type": "string"},
                                                },
                                            },
                                            "required": ["entity", "fields"],
                                            "additionalProperties": False,
                                        },
                                    },
                                    "required": ["name", "source", "target"],
                                    "additionalProperties": False,
                                },
                            },
                        },
                    },
                    "assumptions": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "reasoning": {"type": "string"},
                },
                "required": [
                    "message",
                    "specification",
                    "assumptions",
                    "reasoning",
                ],
                "additionalProperties": False,
            },
        }

        provider_response = self._request_whole_specification(request_payload)

        return parse_whole_specification_response(
            provider_response,
            canonical_version,
            vocabulary_version,
        )
