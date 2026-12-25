"""Ollama Whole Specification Response

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates Ollama whole-specification responses and constructs reviewable proposals.

Responsibilities:
-----------------
- Validate the provider response envelope.
- Extract the proposed specification and assumptions.
- Normalize and validate the specification using the supplied versions.
- Construct the AI whole-specification proposal model."""

from __future__ import annotations

import json

from app.constants.ai_proposal_vocabulary import PROPOSAL_STATUS_PROPOSE
from app.interfaces.ai_provider import AIWholeSpecificationProposal
from app.services.ollama.whole_specification_normalization import (
    normalize_and_validate_specification,
)


def parse_whole_specification_response(
    provider_response: dict,
    canonical_version: str,
    vocabulary_version: str,
) -> AIWholeSpecificationProposal:
    """Validate the Ollama envelope and construct a reviewable proposal."""

    message = provider_response.get("message")
    if not isinstance(message, dict):
        raise RuntimeError("FORGE AI returned an invalid chat response.")

    raw_response = message.get("content")
    if not isinstance(raw_response, str) or not raw_response.strip():
        raise RuntimeError(
            "FORGE AI returned an empty specification proposal.",
        )

    try:
        result = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "FORGE AI returned invalid specification proposal JSON.",
        ) from exc

    if not isinstance(result, dict):
        raise RuntimeError(
            "FORGE AI returned an invalid specification proposal structure.",
        )

    status = PROPOSAL_STATUS_PROPOSE
    response_message = result.get("message")
    specification = result.get("specification")
    assumptions = result.get("assumptions")
    questions: list[str] = []
    reasoning = result.get("reasoning")

    if not isinstance(specification, dict):
        raise RuntimeError(
            "FORGE AI specification proposal is missing specification data.",
        )
    if not isinstance(assumptions, list) or not all(
        isinstance(item, str) for item in assumptions
    ):
        raise RuntimeError(
            "FORGE AI returned invalid specification assumptions.",
        )
    validated_recommendations: list[dict[str, object]] = []
    validated_decision_items: list[dict[str, object]] = []

    if not isinstance(response_message, str) or not response_message.strip():
        raise RuntimeError(
            "FORGE AI returned an invalid specification proposal message.",
        )
    if not isinstance(reasoning, str):
        raise RuntimeError(
            "FORGE AI returned invalid specification proposal reasoning.",
        )
    if not isinstance(assumptions, list) or not all(
        isinstance(item, str) for item in assumptions
    ):
        raise RuntimeError(
            "FORGE AI returned invalid specification assumptions.",
        )

    # Compatibility arrays were required to be empty above.
    # Keep empty lists for the existing result dataclass contract.
    validated_recommendations: list[dict[str, object]] = []
    validated_decision_items: list[dict[str, object]] = []

    if status != PROPOSAL_STATUS_PROPOSE:
        if specification is not None:
            raise RuntimeError(
                "FORGE AI returned a specification for a non-proposal status.",
            )
    else:
        if not isinstance(specification, dict):
            raise RuntimeError(
                "FORGE AI specification proposal is missing specification data.",
            )

        specification, assumptions = normalize_and_validate_specification(
            specification,
            assumptions,
            canonical_version,
            vocabulary_version,
        )

    return AIWholeSpecificationProposal(
        status=status,
        message=response_message.strip(),
        specification=specification,
        assumptions=assumptions,
        clarification_questions=questions,
        reasoning=reasoning.strip(),
        recommendations=validated_recommendations,
        decision_items=validated_decision_items,
    )
