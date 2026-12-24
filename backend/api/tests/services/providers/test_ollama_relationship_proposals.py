"""Tests for Ollama relationship proposal generation."""

import json

import pytest

from app.core.ai_settings import AIConfiguration
from app.services.ollama.provider import OllamaAIProvider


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
        return FakeResponse(json.dumps({
            "message": {
                "content": (
                    proposal_response
                    if isinstance(proposal_response, str)
                    else json.dumps(proposal_response)
                )
            }
        }))

    monkeypatch.setattr(
        "app.services.ollama.provider.urlopen",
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
            "name": "WORK_ORDER",
            "fields": [
                {"name": "work_center_id"},
                {"name": "status"},
            ],
        },
        {
            "name": "WORK_CENTER",
            "fields": [
                {"name": "id"},
                {"name": "name"},
            ],
        },
    ]


def _valid_response():
    return {
        "status": "PROPOSE",
        "message": "A work order belongs to one work center.",
        "proposal": {
            "source_entity": "WORK_ORDER",
            "source_field": "work_center_id",
            "target_entity": "WORK_CENTER",
            "target_field": "id",
            "type": "MANY_TO_ONE",
            "source_participation": "MANDATORY",
            "target_participation": "OPTIONAL",
        },
    }


def test_relationship_create_returns_normalized_proposal(
    monkeypatch,
    entities,
):
    provider, calls = _build_provider(monkeypatch, _valid_response())

    result = provider.propose_relationship(
        mode="CREATE",
        entities=entities,
        request="Each work order belongs to one work center.",
    )

    assert result.status == "PROPOSE"
    assert result.message == "A work order belongs to one work center."
    assert result.proposal == _valid_response()["proposal"]

    assert len(calls) == 1
    assert calls[0]["url"] == "http://localhost:11434/api/chat"
    assert calls[0]["timeout"] == 180.0
    assert calls[0]["payload"]["model"] == "gpt-oss:20b"
    assert calls[0]["payload"]["stream"] is False

    proposal_schema = (
        calls[0]["payload"]["format"]["properties"]["proposal"]["properties"]
    )
    assert proposal_schema["type"]["enum"] == [
        "ONE_TO_ONE",
        "ONE_TO_MANY",
        "MANY_TO_ONE",
        "MANY_TO_MANY",
    ]
    assert proposal_schema["source_participation"]["enum"] == [
        "MANDATORY",
        "OPTIONAL",
    ]
    assert proposal_schema["target_participation"]["enum"] == [
        "MANDATORY",
        "OPTIONAL",
    ]

    user_payload = json.loads(
        calls[0]["payload"]["messages"][1]["content"]
    )
    assert user_payload == {
        "mode": "CREATE",
        "entities": entities,
        "request": "Each work order belongs to one work center.",
        "existing_relationship": None,
    }


def test_relationship_edit_includes_existing_relationship(
    monkeypatch,
    entities,
):
    provider, calls = _build_provider(monkeypatch, _valid_response())
    existing = {
        "source_entity": "WORK_ORDER",
        "source_field": "work_center_id",
        "target_entity": "WORK_CENTER",
        "target_field": "id",
        "type": "MANY_TO_ONE",
    }

    result = provider.propose_relationship(
        mode="EDIT",
        entities=entities,
        request="Make the relationship optional.",
        existing_relationship=existing,
    )

    assert result.status == "PROPOSE"
    user_payload = json.loads(
        calls[0]["payload"]["messages"][1]["content"]
    )
    assert user_payload["mode"] == "EDIT"
    assert user_payload["existing_relationship"] == existing


@pytest.mark.parametrize(
    ("mode", "entities_count", "request_text", "existing", "error"),
    [
        ("INVALID", 2, "Create a relationship", None, "mode"),
        ("CREATE", 1, "Create a relationship", None, "At least two"),
        ("CREATE", 2, "   ", None, "must not be empty"),
        ("EDIT", 2, "Update the relationship", None, "required in EDIT"),
    ],
)
def test_relationship_rejects_invalid_inputs(
    monkeypatch,
    entities,
    mode,
    entities_count,
    request_text,
    existing,
    error,
):
    provider, calls = _build_provider(monkeypatch, _valid_response())

    with pytest.raises(ValueError, match=error):
        provider.propose_relationship(
            mode=mode,
            entities=entities[:entities_count],
            request=request_text,
            existing_relationship=existing,
        )

    assert calls == []


@pytest.mark.parametrize("status", ["CLARIFY", "UNSUPPORTED"])
def test_relationship_non_proposal_status_returns_no_proposal(
    monkeypatch,
    entities,
    status,
):
    response = {
        "status": status,
        "message": "More information is required.",
        "proposal": None,
    }
    provider, _ = _build_provider(monkeypatch, response)

    result = provider.propose_relationship(
        mode="CREATE",
        entities=entities,
        request="Create a relationship.",
    )

    assert result.status == status
    assert result.message == "More information is required."
    assert result.proposal is None


@pytest.mark.parametrize(
    ("proposal", "error"),
    [
        (
            {
                **_valid_response()["proposal"],
                "source_entity": "UNKNOWN_ENTITY",
            },
            "unknown source entity",
        ),
        (
            {
                **_valid_response()["proposal"],
                "target_entity": "UNKNOWN_ENTITY",
            },
            "unknown target entity",
        ),
        (
            {
                **_valid_response()["proposal"],
                "source_field": "unknown_field",
            },
            "unknown source field",
        ),
        (
            {
                **_valid_response()["proposal"],
                "target_field": "unknown_field",
            },
            "unknown target field",
        ),
        (
            {
                **_valid_response()["proposal"],
                "type": "INVALID",
            },
            "invalid relationship type",
        ),
        (
            {
                **_valid_response()["proposal"],
                "source_participation": "INVALID",
            },
            "invalid source participation",
        ),
        (
            {
                **_valid_response()["proposal"],
                "target_participation": "INVALID",
            },
            "invalid target participation",
        ),
        (
            {
                **_valid_response()["proposal"],
                "source_field": "",
            },
            "invalid source_field",
        ),
    ],
)
def test_relationship_rejects_invalid_proposal_data(
    monkeypatch,
    entities,
    proposal,
    error,
):
    provider, _ = _build_provider(
        monkeypatch,
        {
            "status": "PROPOSE",
            "message": "Proposal generated.",
            "proposal": proposal,
        },
    )

    with pytest.raises(RuntimeError, match=error):
        provider.propose_relationship(
            mode="CREATE",
            entities=entities,
            request="Create a relationship.",
        )


@pytest.mark.parametrize(
    ("response", "error"),
    [
        ({}, "invalid chat response"),
        ({"message": {"content": ""}}, "empty relationship proposal"),
        ({"message": {"content": "not-json"}}, "invalid structured"),
        ({"message": {"content": "[]"}}, "invalid relationship proposal structure"),
        (
            {
                "message": {
                    "content": json.dumps({
                        "status": "INVALID",
                        "message": "Invalid status.",
                        "proposal": None,
                    })
                }
            },
            "invalid status",
        ),
        (
            {
                "message": {
                    "content": json.dumps({
                        "status": "CLARIFY",
                        "message": " ",
                        "proposal": None,
                    })
                }
            },
            "invalid message",
        ),
        (
            {
                "message": {
                    "content": json.dumps({
                        "status": "PROPOSE",
                        "message": "Missing proposal.",
                        "proposal": None,
                    })
                }
            },
            "missing proposal data",
        ),
    ],
)
def test_relationship_rejects_malformed_provider_responses(
    monkeypatch,
    entities,
    response,
    error,
):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return json.dumps(response).encode("utf-8")

    def fake_urlopen(request, timeout):
        return FakeResponse()

    monkeypatch.setattr(
        "app.services.ollama.provider.urlopen",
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

    with pytest.raises(RuntimeError, match=error):
        provider.propose_relationship(
            mode="CREATE",
            entities=entities,
            request="Create a relationship.",
        )


def test_relationship_wraps_provider_connection_errors(
    monkeypatch,
    entities,
):
    def failing_urlopen(request, timeout):
        raise OSError("connection refused")

    monkeypatch.setattr(
        "app.services.ollama.provider.urlopen",
        failing_urlopen,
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

    with pytest.raises(RuntimeError, match="could not reach"):
        provider.propose_relationship(
            mode="CREATE",
            entities=entities,
            request="Create a relationship.",
        )
