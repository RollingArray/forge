import json

import pytest

from app.services.ollama_ai_provider import OllamaAIProvider


def _entities(composite=False):
    source_fields = [
        {"name": "SITE_ID", "type": "IDENTIFIER"},
    ]
    target_identity = ["SITE_ID"]

    if composite:
        source_fields.append(
            {"name": "REGION_ID", "type": "IDENTIFIER"}
        )
        target_identity.append("REGION_ID")

    return [
        {
            "name": "WORK_ORDER",
            "fields": source_fields,
            "identity_fields": ["WORK_ORDER_ID"],
        },
        {
            "name": "SITE",
            "fields": [
                {"name": "SITE_ID", "type": "IDENTIFIER"},
                {"name": "REGION_ID", "type": "IDENTIFIER"},
            ],
            "identity_fields": target_identity,
        },
    ]


def _entities_with_two_source_fields():
    entities = _entities()
    entities[0]["fields"].append(
        {"name": "REGION_ID", "type": "IDENTIFIER"}
    )
    return entities


def _proposal(
    source_entity="WORK_ORDER",
    source_fields=None,
    target_entity="SITE",
):
    return {
        "source_entity": source_entity,
        "source_fields": (
            source_fields if source_fields is not None else ["SITE_ID"]
        ),
        "target_entity": target_entity,
    }


def _response(
    status="PROPOSE",
    proposal=None,
    message="Foreign key proposal prepared.",
):
    return {
        "status": status,
        "message": message,
        "proposal": (
            _proposal() if proposal is None and status == "PROPOSE"
            else proposal
        ),
    }


def _provider(monkeypatch, response, timeout=180.0):
    class FakeResponse:
        def __init__(self, content):
            self.content = content.encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return self.content

    calls = []

    def fake_urlopen(request, timeout):
        calls.append(
            {
                "url": request.full_url,
                "timeout": timeout,
                "payload": json.loads(request.data.decode("utf-8")),
            }
        )
        return FakeResponse(
            json.dumps(
                {"message": {"content": json.dumps(response)}}
            )
        )

    monkeypatch.setattr(
        "app.services.ollama_ai_provider.urlopen",
        fake_urlopen,
    )

    from app.services.ollama_ai_provider import AIConfiguration

    provider = OllamaAIProvider(
        AIConfiguration(
            provider="ollama",
            base_url="http://localhost:11434",
            model="gpt-oss:20b",
            capability_timeout_seconds=2.0,
            generation_timeout_seconds=timeout,
        )
    )

    return provider, calls


def test_foreign_key_proposal_create_single_field(monkeypatch):
    provider, calls = _provider(
        monkeypatch,
        _response(
            proposal=_proposal(
                source_fields=[" SITE_ID "],
            )
        ),
    )

    result = provider.propose_foreign_key(
        mode=" create ",
        entities=_entities(),
        request="Link work orders to their site.",
    )

    assert result.status == "PROPOSE"
    assert result.message == "Foreign key proposal prepared."
    assert result.proposal == {
        "source_entity": "WORK_ORDER",
        "source_fields": ["SITE_ID"],
        "target_entity": "SITE",
    }

    assert len(calls) == 1
    assert calls[0]["url"] == "http://localhost:11434/api/chat"
    assert calls[0]["timeout"] == 180.0

    payload = json.loads(
        calls[0]["payload"]["messages"][1]["content"]
    )
    assert payload["mode"] == "CREATE"
    assert payload["request"] == "Link work orders to their site."
    assert payload["entities"] == _entities()


def test_foreign_key_proposal_supports_composite_identity(monkeypatch):
    provider, _ = _provider(
        monkeypatch,
        _response(
            proposal=_proposal(
                source_fields=["SITE_ID", "REGION_ID"],
            )
        ),
    )

    result = provider.propose_foreign_key(
        mode="CREATE",
        entities=_entities(composite=True),
        request="Link work orders to the composite site identity.",
    )

    assert result.proposal == {
        "source_entity": "WORK_ORDER",
        "source_fields": ["SITE_ID", "REGION_ID"],
        "target_entity": "SITE",
    }


def test_foreign_key_proposal_edit_preserves_existing_definition(
    monkeypatch,
):
    existing = {
        "source_entity": "WORK_ORDER",
        "source_fields": ["OLD_SITE_ID"],
        "target_entity": "SITE",
    }
    provider, calls = _provider(
        monkeypatch,
        _response(),
    )

    result = provider.propose_foreign_key(
        mode="EDIT",
        entities=_entities(),
        request="Change the source mapping.",
        existing_foreign_key=existing,
    )

    assert result.status == "PROPOSE"

    payload = json.loads(
        calls[0]["payload"]["messages"][1]["content"]
    )
    assert payload["mode"] == "EDIT"
    assert payload["existing_foreign_key"] == existing


def test_foreign_key_proposal_returns_clarification_without_proposal(
    monkeypatch,
):
    provider, _ = _provider(
        monkeypatch,
        _response(
            status="CLARIFY",
            proposal=None,
            message="Which site should be referenced?",
        ),
    )

    result = provider.propose_foreign_key(
        mode="CREATE",
        entities=_entities(),
        request="Link work orders to a site.",
    )

    assert result.status == "CLARIFY"
    assert result.message == "Which site should be referenced?"
    assert result.proposal is None


@pytest.mark.parametrize(
    ("mode", "entities", "request_text", "existing", "error"),
    [
        (
            "INVALID",
            _entities(),
            "Create a mapping.",
            None,
            "mode must be CREATE or EDIT",
        ),
        (
            "CREATE",
            [_entities()[0]],
            "Create a mapping.",
            None,
            "At least two entities",
        ),
        (
            "CREATE",
            _entities(),
            "   ",
            None,
            "request must not be empty",
        ),
        (
            "EDIT",
            _entities(),
            "Change the mapping.",
            None,
            "Existing foreign key is required",
        ),
    ],
)
def test_foreign_key_proposal_rejects_invalid_requests(
    monkeypatch,
    mode,
    entities,
    request_text,
    existing,
    error,
):
    provider, _ = _provider(monkeypatch, _response())

    with pytest.raises(ValueError, match=error):
        provider.propose_foreign_key(
            mode=mode,
            entities=entities,
            request=request_text,
            existing_foreign_key=existing,
        )


@pytest.mark.parametrize(
    ("proposal", "entities", "error"),
    [
        (
            _proposal(source_entity="UNKNOWN"),
            _entities(),
            "unknown source entity",
        ),
        (
            _proposal(target_entity="UNKNOWN"),
            _entities(),
            "unknown target entity",
        ),
        (
            _proposal(source_fields=["UNKNOWN_FIELD"]),
            _entities(),
            "source fields that do not exist",
        ),
        (
            _proposal(source_entity="WORK_ORDER", target_entity="WORK_ORDER"),
            _entities(),
            "cannot reference the same entity",
        ),
        (
            _proposal(source_fields=["SITE_ID", "REGION_ID"]),
            _entities_with_two_source_fields(),
            "source-field count does not match",
        ),
    ],
)
def test_foreign_key_proposal_rejects_invalid_mappings(
    monkeypatch,
    proposal,
    entities,
    error,
):
    provider, _ = _provider(
        monkeypatch,
        _response(proposal=proposal),
    )

    with pytest.raises(RuntimeError, match=error):
        provider.propose_foreign_key(
            mode="CREATE",
            entities=entities,
            request="Create a foreign key mapping.",
        )


def test_foreign_key_proposal_rejects_target_without_identity(
    monkeypatch,
):
    entities = _entities()
    entities[1]["identity_fields"] = []

    provider, _ = _provider(
        monkeypatch,
        _response(),
    )

    with pytest.raises(RuntimeError, match="without an identity"):
        provider.propose_foreign_key(
            mode="CREATE",
            entities=entities,
            request="Create a foreign key mapping.",
        )


def test_foreign_key_proposal_rejects_non_proposal_with_proposal(
    monkeypatch,
):
    provider, _ = _provider(
        monkeypatch,
        _response(
            status="CLARIFY",
            proposal=_proposal(),
        ),
    )

    with pytest.raises(RuntimeError, match="non-proposal status"):
        provider.propose_foreign_key(
            mode="CREATE",
            entities=_entities(),
            request="Create a foreign key mapping.",
        )


def test_foreign_key_proposal_rejects_invalid_structured_json(
    monkeypatch,
):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return json.dumps(
                {"message": {"content": "{invalid json"}}
            ).encode("utf-8")

    monkeypatch.setattr(
        "app.services.ollama_ai_provider.urlopen",
        lambda request, timeout: FakeResponse(),
    )

    from app.services.ollama_ai_provider import AIConfiguration

    provider = OllamaAIProvider(
        AIConfiguration(
            provider="ollama",
            base_url="http://localhost:11434",
            model="gpt-oss:20b",
            capability_timeout_seconds=2.0,
            generation_timeout_seconds=180.0,
        )
    )

    with pytest.raises(RuntimeError, match="invalid structured foreign key"):
        provider.propose_foreign_key(
            mode="CREATE",
            entities=_entities(),
            request="Create a foreign key mapping.",
        )
