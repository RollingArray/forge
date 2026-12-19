"""Tests for Ollama constraint proposal generation."""

import json

import pytest

from app.core.ai_settings import AIConfiguration
from app.services.ollama_ai_provider import OllamaAIProvider


def _build_provider(monkeypatch, proposal_response):
    """Build a provider with a mocked Ollama response."""

    calls = []

    class FakeResponse:
        def __init__(self, content):
            self.content = content.encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return self.content

    def fake_urlopen(request, timeout):
        calls.append({
            "url": request.full_url,
            "timeout": timeout,
            "payload": json.loads(request.data.decode("utf-8")),
        })

        return FakeResponse(
            json.dumps({
                "message": {
                    "content": (
                        proposal_response
                        if isinstance(proposal_response, str)
                        else json.dumps(proposal_response)
                    )
                }
            })
        )

    monkeypatch.setattr(
        "app.services.ollama_ai_provider.urlopen",
        fake_urlopen,
    )

    provider = OllamaAIProvider(
        AIConfiguration(
            provider="ollama",
            base_url="http://localhost:11434",
            model="gpt-oss:20b",
            thinking_level="low",
            keep_alive="30m",
            capability_timeout_seconds=2.0,
            generation_timeout_seconds=180.0,
        )
    )

    return provider, calls


@pytest.fixture
def entities():
    return [
        {
            "name": "WORK_CENTER",
            "fields": [
                {"name": "capacity"},
                {"name": "status"},
            ],
        }
    ]


def _valid_response():
    return {
        "status": "PROPOSE",
        "message": "A minimum capacity constraint is recommended.",
        "proposal": {
            "entity": "WORK_CENTER",
            "field": "capacity",
            "operator": ">=",
            "value": 10,
        },
    }


def test_constraint_create_returns_normalized_proposal(
    monkeypatch,
    entities,
):
    provider, calls = _build_provider(monkeypatch, _valid_response())

    result = provider.propose_constraint(
        mode="CREATE",
        entities=entities,
        request="Capacity must be at least 10.",
    )

    assert result.status == "PROPOSE"
    assert result.message == (
        "A minimum capacity constraint is recommended."
    )
    assert result.proposal == {
        "entity": "WORK_CENTER",
        "field": "capacity",
        "operator": ">=",
        "value": 10,
    }
    assert len(calls) == 1
    assert calls[0]["url"] == "http://localhost:11434/api/chat"
    assert calls[0]["timeout"] == 180.0

    user_payload = json.loads(
        calls[0]["payload"]["messages"][1]["content"]
    )
    assert user_payload["mode"] == "CREATE"
    assert user_payload["entities"] == entities
    assert user_payload["existing_constraint"] is None


def test_constraint_edit_includes_existing_constraint(
    monkeypatch,
    entities,
):
    provider, calls = _build_provider(monkeypatch, _valid_response())

    existing = {
        "entity": "WORK_CENTER",
        "field": "capacity",
        "operator": ">",
        "value": 5,
    }

    result = provider.propose_constraint(
        mode="EDIT",
        entities=entities,
        request="Increase the minimum capacity to 10.",
        existing_constraint=existing,
    )

    assert result.status == "PROPOSE"

    user_payload = json.loads(
        calls[0]["payload"]["messages"][1]["content"]
    )
    assert user_payload["mode"] == "EDIT"
    assert user_payload["existing_constraint"] == existing


def test_constraint_clarify_returns_no_proposal(
    monkeypatch,
    entities,
):
    response = {
        "status": "CLARIFY",
        "message": "Which capacity field should be constrained?",
        "proposal": None,
    }
    provider, _ = _build_provider(monkeypatch, response)

    result = provider.propose_constraint(
        mode="CREATE",
        entities=entities,
        request="Add a capacity constraint.",
    )

    assert result.status == "CLARIFY"
    assert result.proposal is None


@pytest.mark.parametrize(
    ("proposal", "error_message"),
    [
        (
            {
                "entity": "UNKNOWN_ENTITY",
                "field": "capacity",
                "operator": ">=",
                "value": 10,
            },
            "unknown entity",
        ),
        (
            {
                "entity": "WORK_CENTER",
                "field": "unknown_field",
                "operator": ">=",
                "value": 10,
            },
            "unknown field",
        ),
        (
            {
                "entity": "WORK_CENTER",
                "field": "capacity",
                "operator": "CONTAINS",
                "value": 10,
            },
            "invalid operator",
        ),
        (
            {
                "entity": "WORK_CENTER",
                "field": "capacity",
                "operator": ">=",
                "value": None,
            },
            "invalid value",
        ),
        (
            {
                "entity": "WORK_CENTER",
                "field": "capacity",
                "operator": ">=",
                "value": {"minimum": 10},
            },
            "invalid value",
        ),
    ],
)
def test_constraint_rejects_invalid_proposal_data(
    monkeypatch,
    entities,
    proposal,
    error_message,
):
    response = {
        "status": "PROPOSE",
        "message": "Proposal generated.",
        "proposal": proposal,
    }
    provider, _ = _build_provider(monkeypatch, response)

    with pytest.raises(RuntimeError, match=error_message):
        provider.propose_constraint(
            mode="CREATE",
            entities=entities,
            request="Create a constraint.",
        )


def test_constraint_rejects_malformed_structured_response(
    monkeypatch,
    entities,
):
    provider, _ = _build_provider(
        monkeypatch,
        "this is not valid JSON",
    )

    with pytest.raises(
        RuntimeError,
        match="invalid structured constraint proposal",
    ):
        provider.propose_constraint(
            mode="CREATE",
            entities=entities,
            request="Create a constraint.",
        )
