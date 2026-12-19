"""Ollama Entity Proposals

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements entity proposal generation using the Ollama provider.

Responsibilities:
-----------------
- Build entity proposal requests using the entity system prompt.
- Send the request through the provider capability.
- Parse the provider response into the AI entity proposal contract."""

from __future__ import annotations

import json

from app.interfaces.ai_provider import AIEntityProposal
from app.prompts.entity_proposal_prompt import ENTITY_PROPOSAL_SYSTEM_PROMPT


class EntityProposalMixin:
    def propose_entity(self, prompt: str) -> AIEntityProposal:
            """Generate a structured entity proposal without persisting it."""

            if not isinstance(prompt, str) or not prompt.strip():
                raise ValueError("Entity proposal request must not be empty.")

            request_payload = {
                "model": self._model,
                "messages": [
                    {
                        "role": "system",
                        "content": ENTITY_PROPOSAL_SYSTEM_PROMPT,
                    },
                    {
                        "role": "user",
                        "content": prompt.strip(),
                    },
                ],
                "stream": False,
                "format": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "population": {"type": "integer", "minimum": 0},
                        "reasoning": {"type": "string"},
                    },
                    "required": [
                        "name",
                        "description",
                        "population",
                        "reasoning",
                    ],
                },
            }

            payload = self._request_chat(
                request_payload,
                '_request_entity_proposal',
            )

            message = payload.get("message")
            if not isinstance(message, dict):
                raise RuntimeError("FORGE AI returned an invalid chat response.")

            raw_response = message.get("content")
            if not isinstance(raw_response, str) or not raw_response.strip():
                raise RuntimeError("FORGE AI returned an empty entity proposal.")

            try:
                proposal = json.loads(raw_response)
            except json.JSONDecodeError as exc:
                raise RuntimeError(
                    "FORGE AI returned an invalid entity proposal JSON."
                ) from exc

            if not isinstance(proposal, dict):
                raise RuntimeError("FORGE AI returned an invalid entity proposal.")

            name = proposal.get("name")
            description = proposal.get("description")
            population = proposal.get("population")
            reasoning = proposal.get("reasoning")

            if not isinstance(name, str) or not name.strip():
                raise RuntimeError("FORGE AI entity proposal has an invalid name.")
            if not isinstance(description, str) or not description.strip():
                raise RuntimeError(
                    "FORGE AI entity proposal has an invalid description."
                )
            if isinstance(population, bool) or not isinstance(population, int) or population < 0:
                raise RuntimeError(
                    "FORGE AI entity proposal has an invalid population."
                )
            if not isinstance(reasoning, str) or not reasoning.strip():
                raise RuntimeError(
                    "FORGE AI entity proposal has invalid reasoning."
                )

            return AIEntityProposal(
                name=name.strip(),
                description=description.strip(),
                population=population,
                reasoning=reasoning.strip(),
            )
