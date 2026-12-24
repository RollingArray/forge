"""Ollama Field Proposal Response

Author:
-------
Ranjoy Sen

Purpose:
--------
Parses and validates field proposal responses returned by the Ollama provider.

Responsibilities:
-----------------
- Parse the provider response payload.
- Validate the response structure and field proposal data.
- Construct the normalized AI field proposal representation."""

from __future__ import annotations
import json
from app.constants.specification_vocabulary import (
    FIELD_TYPES,
    SEMANTIC_MODES,
)
from app.constants.ai_proposal_vocabulary import PROPOSAL_STATUSES, PROPOSAL_STATUS_PROPOSE
from app.interfaces.ai_provider import AIFieldProposal

def parse_field_proposal_response(payload):
    message = payload.get('message')
    if not isinstance(message, dict):
        raise RuntimeError('FORGE AI returned an invalid chat response.')
    raw_response = message.get('content')
    if not isinstance(raw_response, str) or not raw_response.strip():
        raise RuntimeError('FORGE AI returned an empty field proposal.')
    try:
        proposal_response = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        raise RuntimeError('FORGE AI returned an invalid structured field proposal.') from exc
    if not isinstance(proposal_response, dict):
        raise RuntimeError('FORGE AI returned an invalid field proposal structure.')
    proposal_status = proposal_response.get('status')
    proposal_message = proposal_response.get('message')
    proposal = proposal_response.get('proposal')
    if proposal_status not in PROPOSAL_STATUSES:
        raise RuntimeError('FORGE AI returned an invalid field proposal status.')
    if not isinstance(proposal_message, str) or not proposal_message.strip():
        raise RuntimeError('FORGE AI field proposal is missing a valid message.')
    if proposal_status != PROPOSAL_STATUS_PROPOSE:
        if proposal is not None:
            raise RuntimeError('FORGE AI returned a proposal for a non-proposal status.')
        return AIFieldProposal(status=proposal_status, message=proposal_message.strip(), proposal=None)
    if not isinstance(proposal, dict):
        raise RuntimeError('FORGE AI PROPOSE response is missing a proposal.')
    field_name = proposal.get('name')
    field_type = proposal.get('type')
    if not isinstance(field_name, str) or not field_name.strip():
        raise RuntimeError('FORGE AI field proposal is missing a valid name.')
    if field_type not in FIELD_TYPES:
        raise RuntimeError('FORGE AI field proposal contains an unsupported field type.')
    identity = proposal.get('identity')
    generation = proposal.get('generation')
    if generation is not None and (not isinstance(generation, dict)):
        raise RuntimeError('FORGE AI field proposal contains invalid generation metadata.')
    if isinstance(generation, dict) and generation.get('generator') == 'SEMANTIC':
        parameters = generation.get('parameters')
        if not isinstance(parameters, dict):
            raise RuntimeError('FORGE AI semantic field proposal requires parameters.')
        description = parameters.get('description')
        if not isinstance(description, str) or not description.strip():
            raise RuntimeError('FORGE AI semantic field proposal requires a valid description.')
        mode = parameters.get('mode')
        if mode not in SEMANTIC_MODES:
            raise RuntimeError("FORGE AI semantic field proposal requires mode 'UNIQUE' or 'VOCABULARY'.")
    if identity is not None and (not isinstance(identity, dict)):
        raise RuntimeError('FORGE AI field proposal contains invalid identity metadata.')
    if generation is not None and (not isinstance(generation, dict)):
        raise RuntimeError('FORGE AI field proposal contains invalid generation metadata.')
    normalized_proposal = {'name': field_name.strip(), 'type': field_type, 'identity': identity, 'generation': generation}
    return AIFieldProposal(status=PROPOSAL_STATUS_PROPOSE, message=proposal_message.strip(), proposal=normalized_proposal)
