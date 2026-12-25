"""Ollama Field Proposals

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements field proposal generation using the Ollama provider.

Responsibilities:
-----------------
- Build field proposal requests using the field system prompt.
- Send the request through the provider capability.
- Delegate response parsing to the field proposal response helper.
- Return the normalized AI field proposal."""

from __future__ import annotations
import json

from app.constants.specification_vocabulary import (
    FIELD_TYPE_VALUES,
    IDENTITY_STRATEGY_SEQUENTIAL_ID,
)
from app.prompts.field_proposal_prompt import FIELD_PROPOSAL_SYSTEM_PROMPT
from app.constants.ai_proposal_vocabulary import PROPOSAL_EDIT_MODE, PROPOSAL_MODES, PROPOSAL_STATUSES
from app.interfaces.ai_provider import AIFieldProposal
from app.services.ollama.field_proposal_response import parse_field_proposal_response

class FieldProposalMixin:

    def propose_field(self, mode: str, entity_name: str, request: str, existing_field: dict[str, object] | None=None) -> AIFieldProposal:
        """Generate a structured FORGE field proposal."""
        normalized_mode = mode.strip().upper()
        normalized_entity_name = entity_name.strip()
        normalized_request = request.strip()
        if normalized_mode not in PROPOSAL_MODES:
            raise ValueError('Field proposal mode must be CREATE or EDIT.')
        if not normalized_entity_name:
            raise ValueError('Field proposal requires an entity name.')
        if not normalized_request:
            raise ValueError('Field proposal requires a user request.')
        user_payload = {'mode': normalized_mode, 'entity_name': normalized_entity_name, 'request': normalized_request}
        if normalized_mode == PROPOSAL_EDIT_MODE:
            if not isinstance(existing_field, dict):
                raise ValueError('EDIT field proposals require an existing field.')
            user_payload['existing_field'] = existing_field
        request_payload = {'model': self._model, 'messages': [{'role': 'system', 'content': FIELD_PROPOSAL_SYSTEM_PROMPT}, {'role': 'user', 'content': json.dumps(user_payload, ensure_ascii=False)}], 'stream': False, 'format': {'type': 'object', 'properties': {'status': {'type': 'string', 'enum': list(PROPOSAL_STATUSES)}, 'message': {'type': 'string'}, 'proposal': {'type': ['object', 'null'], 'properties': {'name': {'type': 'string'}, 'type': {'type': 'string', 'enum': list(FIELD_TYPE_VALUES)}, 'identity': {'type': ['object', 'null'], 'properties': {'strategy': {'type': 'string', 'enum': [IDENTITY_STRATEGY_SEQUENTIAL_ID]}}, 'required': ['strategy']}, 'generation': {'type': ['object', 'null'], 'properties': {'strategy': {'type': ['string', 'null']}, 'distribution': {'type': ['string', 'null']}, 'generator': {'type': ['string', 'null']}, 'parameters': {'type': ['object', 'null']}}}}, 'required': ['name', 'type', 'identity', 'generation']}}, 'required': ['status', 'message', 'proposal']}}
        provider_payload = self._request_field_proposal(request_payload)
        return parse_field_proposal_response(provider_payload)
