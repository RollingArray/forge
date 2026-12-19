"""
identity_proposals.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements AI-assisted entity identity proposals for FORGE.

Responsibilities:
------------------
- Validate identity proposal requests.
- Construct structured identity proposal prompts.
- Validate and normalize identity proposal responses.
"""

from __future__ import annotations

import json
from urllib.error import URLError

from app.interfaces.ai_provider import AIIdentityProposal
from app.prompts.identity_proposal_prompt import (
    IDENTITY_PROPOSAL_SYSTEM_PROMPT,
)


class IdentityProposalMixin:
    """Provides AI-assisted entity identity proposal capabilities."""

    def propose_identity(
        self,
        mode: str,
        entity_name: str,
        fields: list[dict[str, object]],
        request: str,
        existing_identity: dict[str, object] | None = None,
    ) -> AIIdentityProposal:
        """Generate a structured FORGE entity identity proposal."""

        normalized_mode = mode.strip().upper()

        if normalized_mode not in {"CREATE", "EDIT"}:
            raise ValueError(
                "Identity proposal mode must be CREATE or EDIT.",
            )

        normalized_entity_name = entity_name.strip()

        if not normalized_entity_name:
            raise ValueError(
                "Entity name must not be empty.",
            )

        if not fields:
            raise ValueError(
                "At least one entity field is required.",
            )

        normalized_request = request.strip()

        if not normalized_request:
            raise ValueError(
                "Identity proposal request must not be empty.",
            )

        if normalized_mode == "EDIT" and existing_identity is None:
            raise ValueError(
                "Existing identity is required in EDIT mode.",
            )

        payload = {
            "mode": normalized_mode,
            "entity_name": normalized_entity_name,
            "fields": fields,
            "request": normalized_request,
            "existing_identity": existing_identity,
        }

        request_payload = {
            "model": self._model,
            "messages": [
                {
                    "role": "system",
                    "content": IDENTITY_PROPOSAL_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": json.dumps(payload),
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
                            "fields": {
                                "type": "array",
                                "items": {
                                    "type": "string",
                                },
                            },
                        },
                        "required": [
                            "fields",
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

        try:
            provider_response = self._request_identity_proposal(
                request_payload,
            )
        except (OSError, URLError) as exc:
            raise RuntimeError(
                "FORGE AI could not reach the configured Ollama provider.",
            ) from exc

        message = provider_response.get("message")

        if not isinstance(message, dict):
            raise RuntimeError(
                "FORGE AI returned an invalid chat response.",
            )

        raw_response = message.get("content")

        if not isinstance(raw_response, str) or not raw_response.strip():
            raise RuntimeError(
                "FORGE AI returned an empty identity proposal.",
            )

        try:
            proposal_response = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "FORGE AI returned an invalid structured identity proposal.",
            ) from exc

        if not isinstance(proposal_response, dict):
            raise RuntimeError(
                "FORGE AI returned an invalid identity proposal structure.",
            )

        status = proposal_response.get("status")
        response_message = proposal_response.get("message")
        proposal = proposal_response.get("proposal")

        if status not in {
            "PROPOSE",
            "CLARIFY",
            "UNSUPPORTED",
        }:
            raise RuntimeError(
                "FORGE AI identity proposal returned an invalid status.",
            )

        if (
            not isinstance(response_message, str)
            or not response_message.strip()
        ):
            raise RuntimeError(
                "FORGE AI identity proposal returned an invalid message.",
            )

        if status == "PROPOSE":
            if not isinstance(proposal, dict):
                raise RuntimeError(
                    "FORGE AI identity proposal is missing proposal data.",
                )

            proposed_fields = proposal.get("fields")

            if not isinstance(proposed_fields, list):
                raise RuntimeError(
                    "FORGE AI identity proposal fields must be a list.",
                )

            available_fields = {
                field.get("name")
                for field in fields
                if isinstance(field, dict)
            }

            if not proposed_fields:
                raise RuntimeError(
                    "FORGE AI identity proposal must contain at least "
                    "one field.",
                )

            if any(
                not isinstance(field, str)
                or field not in available_fields
                for field in proposed_fields
            ):
                raise RuntimeError(
                    "FORGE AI identity proposal contains a field "
                    "that does not exist on the entity.",
                )

            if len(proposed_fields) != len(set(proposed_fields)):
                raise RuntimeError(
                    "FORGE AI identity proposal contains duplicate fields.",
                )

            proposal = {
                "fields": proposed_fields,
            }

        else:
            proposal = None

        return AIIdentityProposal(
            status=status,
            message=response_message.strip(),
            proposal=proposal,
        )
