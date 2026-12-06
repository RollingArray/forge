import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import patterns as patterns_api
from app.interfaces.auth_user import AuthUser


USER = AuthUser(
    user_id="test-user",
    email="test@example.com",
    display_name="Test User",
)


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(patterns_api.router, prefix="/api/v1")
    app.dependency_overrides[
        patterns_api.get_authenticated_user
    ] = lambda: USER

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_preview_returns_requested_number_of_values(client):
    response = client.post(
        "/api/v1/patterns/preview",
        json={
            "pattern": "SUP-#{6}",
            "sample_count": 3,
        },
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["valid"] is True
    assert len(payload["preview_values"]) == 3
    assert all(
        len(value) == 10
        and value.startswith("SUP-")
        and value[4:].isdigit()
        for value in payload["preview_values"]
    )


def test_preview_is_deterministic_across_requests(client):
    request = {
        "pattern": "CTR-(IN|US|UK)-{2026..2030}-#{6}",
        "sample_count": 3,
    }

    first = client.post("/api/v1/patterns/preview", json=request)
    second = client.post("/api/v1/patterns/preview", json=request)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()


def test_preview_preserves_leading_and_trailing_pattern_whitespace(client):
    pattern = "  BCD  "

    response = client.post(
        "/api/v1/patterns/preview",
        json={"pattern": pattern, "sample_count": 1},
    )

    assert response.status_code == 200
    assert response.json()["preview_values"] == [pattern]


def test_preview_rejects_malformed_pattern(client):
    response = client.post(
        "/api/v1/patterns/preview",
        json={"pattern": "(IN|US", "sample_count": 1},
    )

    assert response.status_code == 422
    assert "detail" in response.json()


def test_preview_rejects_whitespace_only_pattern(client):
    response = client.post(
        "/api/v1/patterns/preview",
        json={"pattern": "   ", "sample_count": 1},
    )

    assert response.status_code == 422


@pytest.mark.parametrize("sample_count", [0, 6])
def test_preview_rejects_sample_count_outside_supported_range(
    client,
    sample_count,
):
    response = client.post(
        "/api/v1/patterns/preview",
        json={
            "pattern": "SUP-#{6}",
            "sample_count": sample_count,
        },
    )

    assert response.status_code == 422


def test_preview_rejects_pattern_longer_than_parser_limit(client):
    response = client.post(
        "/api/v1/patterns/preview",
        json={"pattern": "A" * 513, "sample_count": 1},
    )

    assert response.status_code == 422


def test_preview_rejects_unexpected_request_properties(client):
    response = client.post(
        "/api/v1/patterns/preview",
        json={
            "pattern": "SUP-#{6}",
            "sample_count": 1,
            "unexpected": True,
        },
    )

    assert response.status_code == 422
