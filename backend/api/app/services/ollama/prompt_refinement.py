"""Ollama Prompt Refinement

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements specification prompt refinement through the Ollama provider.

Responsibilities:
-----------------
- Validate prompt refinement input.
- Build structured Ollama refinement requests.
- Delegate HTTP transport to the provider.
- Delegate response validation to the refinement response helper."""
import json
from app.interfaces.ai_provider import AIPromptRefinement
from app.prompts.prompt_refinement_prompt import PROMPT_REFINEMENT_SYSTEM_PROMPT
from app.services.ollama.prompt_refinement_response import parse_prompt_refinement_response

class PromptRefinementMixin:
    """Provides Ollama prompt refinement functionality."""

    def refine_specification_prompt(self, prompt: str) -> AIPromptRefinement:
        """Refine an informal description without creating a specification."""
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError('Prompt refinement request must not be empty.')
        if len(prompt.strip()) > 20000:
            raise ValueError('Prompt refinement request exceeds 20000 characters.')
        request_payload = {'model': self._model, 'messages': [{'role': 'system', 'content': PROMPT_REFINEMENT_SYSTEM_PROMPT}, {'role': 'user', 'content': json.dumps({'user_input': prompt.strip()}, ensure_ascii=False)}], 'stream': False, 'format': {'type': 'object', 'properties': {'refined_prompt': {'type': 'string'}, 'completeness_status': {'type': 'string', 'enum': ['INCOMPLETE', 'NEEDS_REVIEW', 'READY_FOR_SPECIFICATION']}, 'summary': {'type': 'string'}, 'understood_requirements': {'type': 'array', 'items': {'type': 'string'}}, 'assumptions': {'type': 'array', 'items': {'type': 'string'}}, 'open_questions': {'type': 'array', 'items': {'type': 'object', 'properties': {'id': {'type': 'string'}, 'question': {'type': 'string'}, 'answer_type': {'type': 'string', 'enum': ['yes_no', 'integer', 'decimal', 'text', 'field', 'operator', 'choice']}, 'options': {'type': 'array', 'items': {'type': 'string'}}, 'suggested_answer': {'type': ['string', 'null']}, 'recommendation_rationale': {'type': ['string', 'null']}, 'required': {'type': 'boolean'}}, 'required': ['id', 'question', 'answer_type', 'options', 'suggested_answer', 'recommendation_rationale', 'required'], 'additionalProperties': False}}, 'missing_requirements': {'type': 'array', 'items': {'type': 'string'}}}, 'required': ['refined_prompt', 'completeness_status', 'summary', 'understood_requirements', 'assumptions', 'open_questions', 'missing_requirements'], 'additionalProperties': False}}
        provider_response = self._request_prompt_refinement(request_payload)
        return parse_prompt_refinement_response(provider_response)
