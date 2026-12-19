"""Ollama Data Model Proposals

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements data-model proposal generation using the Ollama provider.

Responsibilities:
-----------------
- Build the data-model proposal request from the configured system prompt.
- Send the request through the provider capability.
- Parse the provider response into the AI data-model proposal contract."""

from __future__ import annotations

import json

from app.interfaces.ai_provider import AIDataModelProposal
from app.prompts.data_model_prompt import DATA_MODEL_PROPOSAL_SYSTEM_PROMPT


class DataModelProposalMixin:
    def suggest_data_model(
            self,
            prompt: str,
        ) -> AIDataModelProposal:
            """Generate a structured Data Model proposal from user intent."""

            system_prompt = DATA_MODEL_PROPOSAL_SYSTEM_PROMPT

            request_payload = {
                "model": self._model,
                "messages": [
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                "stream": False,
                "format": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                        },
                        "description": {
                            "type": "string",
                        },
                        "suggested_tags": {
                            "type": "array",
                            "items": {
                                "type": "string",
                            },
                        },
                        "reasoning": {
                            "type": "string",
                        },
                    },
                    "required": [
                        "name",
                        "description",
                        "suggested_tags",
                        "reasoning",
                    ],
                },
            }

            payload = self._request_chat(
                request_payload,
                '_request_data_model_proposal',
            )

            message = payload.get("message")

            if not isinstance(message, dict):
                raise RuntimeError(
                    "FORGE AI returned an invalid chat response.",
                )

            raw_response = message.get("content")

            if not isinstance(raw_response, str) or not raw_response.strip():
                raise RuntimeError(
                    "FORGE AI returned an empty proposal.",
                )

            try:
                proposal = json.loads(raw_response)
            except json.JSONDecodeError as exc:
                raise RuntimeError(
                    "FORGE AI returned an invalid structured proposal.",
                ) from exc

            if not isinstance(proposal, dict):
                raise RuntimeError(
                    "FORGE AI returned an invalid proposal structure.",
                )

            name = proposal.get("name")
            description = proposal.get("description")
            suggested_tags = proposal.get("suggested_tags")
            reasoning = proposal.get("reasoning")

            if not isinstance(name, str) or not name.strip():
                raise RuntimeError(
                    "FORGE AI proposal is missing a valid name.",
                )

            if not isinstance(description, str):
                raise RuntimeError(
                    "FORGE AI proposal is missing a valid description.",
                )

            if not isinstance(suggested_tags, list):
                raise RuntimeError(
                    "FORGE AI proposal is missing valid suggested tags.",
                )

            if not all(
                isinstance(tag, str) and tag.strip()
                for tag in suggested_tags
            ):
                raise RuntimeError(
                    "FORGE AI proposal contains invalid suggested tags.",
                )

            if not isinstance(reasoning, str):
                raise RuntimeError(
                    "FORGE AI proposal is missing valid reasoning.",
                )

            return AIDataModelProposal(
                name=name.strip(),
                description=description.strip(),
                suggested_tags=[
                    tag.strip()
                    for tag in suggested_tags
                ],
                reasoning=reasoning.strip(),
            )
