"""
relationship_proposals.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements structured relationship proposal generation for Ollama.

Responsibilities:
------------------
- Validate relationship proposal requests.
- Parse and validate structured model responses.
- Ensure proposed entities and fields exist in the supplied model.
"""

import json

from app.interfaces.ai_provider import AIRelationshipProposal
from app.services.ollama.relationship_response import build_relationship_proposal
from app.prompts.relationship_proposal_prompt import (
    RELATIONSHIP_PROPOSAL_SYSTEM_PROMPT,
)


class RelationshipProposalMixin:
    """Provides relationship proposal capabilities."""

    def propose_relationship(
        self,
        mode: str,
        entities: list[dict[str, object]],
        request: str,
        existing_relationship: dict[str, object] | None = None,
    ) -> AIRelationshipProposal:
        """Generate a structured FORGE relationship proposal."""

        normalized_mode = mode.strip().upper()
        normalized_request = request.strip()

        if normalized_mode not in {"CREATE", "EDIT"}:
            raise ValueError(
                "Relationship proposal mode must be CREATE or EDIT.",
            )

        if len(entities) < 2:
            raise ValueError(
                "At least two entities are required for a relationship proposal.",
            )

        if not normalized_request:
            raise ValueError(
                "Relationship proposal request must not be empty.",
            )

        if normalized_mode == "EDIT" and existing_relationship is None:
            raise ValueError(
                "Existing relationship is required in EDIT mode.",
            )

        payload = {
            "mode": normalized_mode,
            "entities": entities,
            "request": normalized_request,
            "existing_relationship": existing_relationship,
        }

        request_payload = {
            "model": self._model,
            "messages": [
                {
                    "role": "system",
                    "content": RELATIONSHIP_PROPOSAL_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        payload,
                        ensure_ascii=False,
                    ),
                },
            ],
            "stream": False,
            "format": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": [
                            "PROPOSE",
                            "CLARIFY",
                            "UNSUPPORTED",
                        ],
                    },
                    "message": {
                        "type": "string",
                    },
                    "proposal": {
                        "type": [
                            "object",
                            "null",
                        ],
                        "properties": {
                            "source_entity": {"type": "string"},
                            "source_field": {"type": "string"},
                            "target_entity": {"type": "string"},
                            "target_field": {"type": "string"},
                            "type": {
                                "type": "string",
                                "enum": [
                                    "ONE_TO_ONE",
                                    "ONE_TO_MANY",
                                    "MANY_TO_ONE",
                                    "MANY_TO_MANY",
                                ],
                            },
                            "source_participation": {
                                "type": "string",
                                "enum": [
                                    "MANDATORY",
                                    "OPTIONAL",
                                ],
                            },
                            "target_participation": {
                                "type": "string",
                                "enum": [
                                    "MANDATORY",
                                    "OPTIONAL",
                                ],
                            },
                        },
                        "required": [
                            "source_entity",
                            "source_field",
                            "target_entity",
                            "target_field",
                            "type",
                            "source_participation",
                            "target_participation",
                        ],
                        "additionalProperties": False,
                    },
                },
                "required": [
                    "status",
                    "message",
                    "proposal",
                ],
                "additionalProperties": False,
            },
        }

        provider_response = self._request_relationship_proposal(
            request_payload
        )

        message = provider_response.get("message")

        if not isinstance(message, dict):
            raise RuntimeError(
                "FORGE AI returned an invalid chat response.",
            )

        raw_response = message.get("content")

        if not isinstance(raw_response, str) or not raw_response.strip():
            raise RuntimeError(
                "FORGE AI returned an empty relationship proposal.",
            )

        try:
            proposal_response = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "FORGE AI returned an invalid structured relationship proposal.",
            ) from exc

        return build_relationship_proposal(proposal_response, entities)
