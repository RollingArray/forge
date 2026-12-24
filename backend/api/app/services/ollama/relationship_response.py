"""
relationship_response.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates and normalizes structured Ollama relationship proposal responses.

Responsibilities:
------------------
- Validate response status and message.
- Validate proposed relationship attributes.
- Verify referenced entities and fields.
- Construct the normalized AIRelationshipProposal result.
"""

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_VALUES,
    RELATIONSHIP_TYPES,
)
from app.constants.ai_proposal_vocabulary import PROPOSAL_STATUSES, PROPOSAL_STATUS_PROPOSE
from app.interfaces.ai_provider import AIRelationshipProposal


def build_relationship_proposal(
    proposal_response: dict[str, object],
    entities: list[dict[str, object]],
) -> AIRelationshipProposal:
    """Validate and normalize a structured relationship proposal."""

    if not isinstance(proposal_response, dict):
        raise RuntimeError(
            "FORGE AI returned an invalid relationship proposal structure.",
        )

    proposal_status = proposal_response.get("status")
    response_message = proposal_response.get("message")
    proposal = proposal_response.get("proposal")

    if proposal_status not in PROPOSAL_STATUSES:
        raise RuntimeError(
            "FORGE AI relationship proposal returned an invalid status.",
        )

    if (
        not isinstance(response_message, str)
        or not response_message.strip()
    ):
        raise RuntimeError(
            "FORGE AI relationship proposal returned an invalid message.",
        )

    if proposal_status == PROPOSAL_STATUS_PROPOSE:
        if not isinstance(proposal, dict):
            raise RuntimeError(
                "FORGE AI relationship proposal is missing proposal data.",
            )

        for field_name in (
            "source_entity",
            "source_field",
            "target_entity",
            "target_field",
        ):
            value = proposal.get(field_name)
            if not isinstance(value, str) or not value.strip():
                raise RuntimeError(
                    f"FORGE AI relationship proposal contains "
                    f"an invalid {field_name}.",
                )

        if proposal.get("type") not in RELATIONSHIP_TYPES:
            raise RuntimeError(
                "FORGE AI relationship proposal contains "
                "an invalid relationship type.",
            )

        if (
            proposal.get("source_participation")
            not in RELATIONSHIP_PARTICIPATION_VALUES
        ):
            raise RuntimeError(
                "FORGE AI relationship proposal contains "
                "invalid source participation.",
            )

        if (
            proposal.get("target_participation")
            not in RELATIONSHIP_PARTICIPATION_VALUES
        ):
            raise RuntimeError(
                "FORGE AI relationship proposal contains "
                "invalid target participation.",
            )

        available_entities = {
            entity.get("name")
            for entity in entities
            if isinstance(entity, dict)
        }

        source_entity = proposal["source_entity"]
        target_entity = proposal["target_entity"]

        if source_entity not in available_entities:
            raise RuntimeError(
                "FORGE AI relationship proposal references "
                "an unknown source entity.",
            )

        if target_entity not in available_entities:
            raise RuntimeError(
                "FORGE AI relationship proposal references "
                "an unknown target entity.",
            )

        entity_fields = {
            entity.get("name"): {
                field.get("name")
                for field in entity.get("fields", [])
                if isinstance(field, dict)
            }
            for entity in entities
            if isinstance(entity, dict)
        }

        if proposal["source_field"] not in entity_fields.get(
            source_entity,
            set(),
        ):
            raise RuntimeError(
                "FORGE AI relationship proposal references "
                "an unknown source field.",
            )

        if proposal["target_field"] not in entity_fields.get(
            target_entity,
            set(),
        ):
            raise RuntimeError(
                "FORGE AI relationship proposal references "
                "an unknown target field.",
            )

        proposal = {
            "source_entity": source_entity,
            "source_field": proposal["source_field"],
            "target_entity": target_entity,
            "target_field": proposal["target_field"],
            "type": proposal["type"],
            "source_participation": proposal["source_participation"],
            "target_participation": proposal["target_participation"],
        }

    else:
        proposal = None

    return AIRelationshipProposal(
        status=proposal_status,
        message=response_message.strip(),
        proposal=proposal,
    )
