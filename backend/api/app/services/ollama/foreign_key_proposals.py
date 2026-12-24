"""
foreign_key_proposals.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements AI-assisted foreign-key proposal generation for FORGE.

Responsibilities:
------------------
- Validate foreign-key proposal requests.
- Construct structured proposal prompts.
- Validate source and target entity references.
- Validate source fields against entity metadata.
- Validate target identity and composite mappings.
- Normalize structured foreign-key proposals.
"""

from __future__ import annotations

import json
from typing import Callable
from urllib.error import URLError

from app.constants.ai_proposal_vocabulary import PROPOSAL_EDIT_MODE, PROPOSAL_MODES, PROPOSAL_STATUSES, PROPOSAL_STATUS_PROPOSE
from app.interfaces.ai_provider import AIForeignKeyProposal
from app.prompts.foreign_key_proposal_prompt import (
    FORGE_FOREIGN_KEY_PROPOSAL_SYSTEM_PROMPT,
)


def _propose_foreign_key(model: str, request_foreign_key_proposal: Callable[[dict[str, object]], dict[str, object]], mode: str, entities: list[dict[str, object]], request: str, existing_foreign_key: dict[str, object] | None=None) -> AIForeignKeyProposal:
    """Generate a structured FORGE foreign key proposal."""
    normalized_mode = mode.strip().upper()
    normalized_request = request.strip()
    if normalized_mode not in PROPOSAL_MODES:
        raise ValueError('Foreign key proposal mode must be CREATE or EDIT.')
    if len(entities) < 2:
        raise ValueError('At least two entities are required for a foreign key proposal.')
    if not normalized_request:
        raise ValueError('Foreign key proposal request must not be empty.')
    if normalized_mode == PROPOSAL_EDIT_MODE and existing_foreign_key is None:
        raise ValueError('Existing foreign key is required in EDIT mode.')
    payload = {'mode': normalized_mode, 'entities': entities, 'request': normalized_request, 'existing_foreign_key': existing_foreign_key}
    request_payload = {'model': model, 'messages': [{'role': 'system', 'content': FORGE_FOREIGN_KEY_PROPOSAL_SYSTEM_PROMPT}, {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)}], 'stream': False, 'format': {'type': 'object', 'properties': {'status': {'type': 'string', 'enum': list(PROPOSAL_STATUSES)}, 'message': {'type': 'string'}, 'proposal': {'type': ['object', 'null'], 'properties': {'source_entity': {'type': 'string'}, 'source_fields': {'type': 'array', 'items': {'type': 'string'}}, 'target_entity': {'type': 'string'}}, 'required': ['source_entity', 'source_fields', 'target_entity'], 'additionalProperties': False}}, 'required': ['status', 'message', 'proposal'], 'additionalProperties': False}}
    try:
        provider_response = request_foreign_key_proposal(request_payload)
    except (OSError, URLError) as exc:
        raise RuntimeError('FORGE AI could not reach the configured Ollama provider.') from exc
    message = provider_response.get('message')
    if not isinstance(message, dict):
        raise RuntimeError('FORGE AI returned an invalid chat response.')
    raw_response = message.get('content')
    if not isinstance(raw_response, str) or not raw_response.strip():
        raise RuntimeError('FORGE AI returned an empty foreign key proposal.')
    try:
        proposal_response = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        raise RuntimeError('FORGE AI returned an invalid structured foreign key proposal.') from exc
    if not isinstance(proposal_response, dict):
        raise RuntimeError('FORGE AI returned an invalid foreign key proposal structure.')
    proposal_status = proposal_response.get('status')
    response_message = proposal_response.get('message')
    proposal = proposal_response.get('proposal')
    if proposal_status not in PROPOSAL_STATUSES:
        raise RuntimeError('FORGE AI foreign key proposal returned an invalid status.')
    if not isinstance(response_message, str) or not response_message.strip():
        raise RuntimeError('FORGE AI foreign key proposal returned an invalid message.')
    if proposal_status != PROPOSAL_STATUS_PROPOSE:
        if proposal is not None:
            raise RuntimeError('FORGE AI returned a proposal for a non-proposal status.')
        return AIForeignKeyProposal(status=proposal_status, message=response_message.strip(), proposal=None)
    if not isinstance(proposal, dict):
        raise RuntimeError('FORGE AI foreign key proposal is missing proposal data.')
    source_entity = proposal.get('source_entity')
    source_fields = proposal.get('source_fields')
    target_entity = proposal.get('target_entity')
    if not isinstance(source_entity, str) or not source_entity.strip():
        raise RuntimeError('FORGE AI foreign key proposal contains an invalid source entity.')
    if not isinstance(source_fields, list) or not source_fields or (not all((isinstance(field, str) and field.strip() for field in source_fields))):
        raise RuntimeError('FORGE AI foreign key proposal contains invalid source fields.')
    if not isinstance(target_entity, str) or not target_entity.strip():
        raise RuntimeError('FORGE AI foreign key proposal contains an invalid target entity.')
    normalized_source_entity = source_entity.strip()
    normalized_source_fields = [field.strip() for field in source_fields]
    normalized_target_entity = target_entity.strip()
    if normalized_source_entity == normalized_target_entity:
        raise RuntimeError('FORGE AI foreign key proposal cannot reference the same entity.')
    entity_by_name = {item.get('name'): item for item in entities if isinstance(item, dict) and item.get('name')}
    source_metadata = entity_by_name.get(normalized_source_entity)
    target_metadata = entity_by_name.get(normalized_target_entity)
    if source_metadata is None:
        raise RuntimeError('FORGE AI foreign key proposal contains an unknown source entity.')
    if target_metadata is None:
        raise RuntimeError('FORGE AI foreign key proposal contains an unknown target entity.')
    source_metadata_fields = {field.get('name') for field in source_metadata.get('fields', []) if isinstance(field, dict) and field.get('name')}
    missing_source_fields = [field for field in normalized_source_fields if field not in source_metadata_fields]
    if missing_source_fields:
        raise RuntimeError('FORGE AI foreign key proposal contains source fields that do not exist: ' + ', '.join(missing_source_fields))
    target_identity_fields = target_metadata.get('identity_fields', [])
    if not isinstance(target_identity_fields, list) or not target_identity_fields:
        raise RuntimeError('FORGE AI foreign key proposal targets an entity without an identity.')
    if len(normalized_source_fields) != len(target_identity_fields):
        raise RuntimeError('FORGE AI foreign key proposal source-field count does not match the target identity.')
    return AIForeignKeyProposal(status=proposal_status, message=response_message.strip(), proposal={'source_entity': normalized_source_entity, 'source_fields': normalized_source_fields, 'target_entity': normalized_target_entity})

class ForeignKeyProposalMixin:
    """Exposes AI-assisted foreign-key proposal capabilities."""

    def propose_foreign_key(
        self,
        mode: str,
        entities: list[dict[str, object]],
        request: str,
        existing_foreign_key: dict[str, object] | None = None,
    ) -> AIForeignKeyProposal:
        """Generate a structured FORGE foreign-key proposal."""

        return _propose_foreign_key(
            self._model,
            self._request_foreign_key_proposal,
            mode,
            entities,
            request,
            existing_foreign_key,
        )
