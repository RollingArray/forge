"""Ollama Prompt Refinement Response

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates and normalizes prompt refinement responses returned by Ollama.

Responsibilities:
-----------------
- Validate the provider response envelope.
- Validate refinement fields and clarification questions.
- Construct normalized prompt refinement models."""

import json

from app.interfaces.ai_provider import AIPromptRefinement, AIPromptRefinementQuestion

def parse_prompt_refinement_response(provider_response: dict[str, object]) -> AIPromptRefinement:
    message = provider_response.get('message')
    if not isinstance(message, dict):
        raise RuntimeError('FORGE AI returned an invalid chat response.')
    raw_response = message.get('content')
    if not isinstance(raw_response, str) or not raw_response.strip():
        raise RuntimeError('FORGE AI returned an empty prompt refinement.')
    try:
        result = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        raise RuntimeError('FORGE AI returned invalid prompt refinement JSON.') from exc
    expected_keys = {'refined_prompt', 'completeness_status', 'summary', 'understood_requirements', 'assumptions', 'open_questions', 'missing_requirements'}
    if not isinstance(result, dict) or set(result) != expected_keys:
        raise RuntimeError('FORGE AI returned an invalid prompt refinement structure.')
    refined_prompt = result['refined_prompt']
    status = result['completeness_status']
    summary = result['summary']
    if not isinstance(refined_prompt, str) or not refined_prompt.strip():
        raise RuntimeError('FORGE AI returned an empty refined prompt.')
    if status not in {'INCOMPLETE', 'NEEDS_REVIEW', 'READY_FOR_SPECIFICATION'}:
        raise RuntimeError('FORGE AI returned an invalid completeness status.')
    if not isinstance(summary, str) or not summary.strip():
        raise RuntimeError('FORGE AI returned an invalid refinement summary.')
    list_fields = ('understood_requirements', 'assumptions', 'missing_requirements')
    for field_name in list_fields:
        value = result[field_name]
        if not isinstance(value, list) or not all((isinstance(item, str) for item in value)):
            raise RuntimeError(f"FORGE AI returned invalid {field_name.replace('_', ' ')}.")
    raw_questions = result['open_questions']
    if not isinstance(raw_questions, list):
        raise RuntimeError('FORGE AI returned invalid refinement questions.')
    questions: list[AIPromptRefinementQuestion] = []
    question_ids: set[str] = set()
    for item in raw_questions:
        if not isinstance(item, dict) or set(item) != {'id', 'question', 'answer_type', 'options', 'suggested_answer', 'recommendation_rationale', 'required'}:
            raise RuntimeError('FORGE AI returned a malformed refinement question.')
        question_id = item['id']
        question_text = item['question']
        answer_type = item['answer_type']
        options = item['options']
        suggested_answer = item['suggested_answer']
        rationale = item['recommendation_rationale']
        required = item['required']
        if not isinstance(question_id, str) or not question_id.strip():
            raise RuntimeError('FORGE AI returned an invalid question id.')
        if question_id in question_ids:
            raise RuntimeError('FORGE AI returned duplicate question ids.')
        if not isinstance(question_text, str) or not question_text.strip():
            raise RuntimeError('FORGE AI returned an invalid question.')
        if answer_type not in {'yes_no', 'integer', 'decimal', 'text', 'field', 'operator', 'choice'}:
            raise RuntimeError('FORGE AI returned an invalid question answer type.')
        if not isinstance(options, list) or not all((isinstance(option, str) and option.strip() for option in options)):
            raise RuntimeError('FORGE AI returned invalid question options.')
        if len(options) > 50 or len(set(options)) != len(options):
            raise RuntimeError('FORGE AI returned duplicate or excessive question options.')
        if answer_type == 'yes_no' and options != ['Yes', 'No']:
            raise RuntimeError('FORGE AI yes/no questions must use Yes and No options.')
        if answer_type == 'operator' and (not options or any((option not in {'=', '!=', '<', '<=', '>', '>='} for option in options))):
            raise RuntimeError('FORGE AI returned invalid comparison operator options.')
        if answer_type == 'choice' and (not options):
            raise RuntimeError('FORGE AI choice questions must provide options.')
        if answer_type not in {'yes_no', 'operator', 'choice'} and options:
            raise RuntimeError('FORGE AI supplied options for an answer type that does not use them.')
        if suggested_answer is not None and (not isinstance(suggested_answer, str)):
            raise RuntimeError('FORGE AI returned an invalid suggested answer.')
        if rationale is not None and (not isinstance(rationale, str)):
            raise RuntimeError('FORGE AI returned an invalid recommendation rationale.')
        if not isinstance(required, bool):
            raise RuntimeError('FORGE AI returned an invalid question flag.')
        question_ids.add(question_id)
        questions.append(AIPromptRefinementQuestion(id=question_id, question=question_text.strip(), answer_type=answer_type, options=options, suggested_answer=suggested_answer.strip() if isinstance(suggested_answer, str) else None, recommendation_rationale=rationale.strip() if isinstance(rationale, str) and rationale.strip() else None, required=required))
    return AIPromptRefinement(refined_prompt=refined_prompt.strip(), completeness_status=status, summary=summary.strip(), understood_requirements=result['understood_requirements'], assumptions=result['assumptions'], open_questions=questions, missing_requirements=result['missing_requirements'])
