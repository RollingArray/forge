import pytest

from app.services.ai_service import AIService


class ScriptedProvider:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def generate_semantic_values_once(
        self,
        *,
        description,
        mode,
        count,
        exclude_values=None,
        on_call_completed=None,
        on_progress=None,
    ):
        self.calls.append({
            "description": description,
            "mode": mode,
            "count": count,
            "exclude_values": list(exclude_values or []),
        })

        response = self.responses.pop(0)
        values = response["values"]
        requested = count

        if on_progress:
            on_progress({
                "status": "STARTED",
                "attempt_number": 1,
                "max_attempts": 1,
                "requested_count": requested,
                "total_count": requested,
                "total_unique_count": 0,
                "refill": False,
            })

        if on_call_completed:
            on_call_completed(requested, len(values), 0.1, False)

        if on_progress:
            on_progress({
                "status": "COMPLETED",
                "attempt_number": 1,
                "max_attempts": 1,
                "requested_count": requested,
                "returned_count": len(values),
                "new_unique_count": len(values),
                "duplicate_count": 0,
                "total_count": requested,
                "total_unique_count": len(values),
                "elapsed_seconds": 0.1,
                "effective_yield": len(values) / max(1, requested),
                "refill": False,
            })

        return values

    def generate_semantic_values(self, **kwargs):
        return ["VOCABULARY"]


def test_continuous_reconciliation_recalculates_after_every_call():
    provider = ScriptedProvider([
        {"values": [f"Value {i}" for i in range(15)]},
        {"values": [f"Value {i}" for i in range(15, 45)]},
        {"values": [f"Value {i}" for i in range(45, 60)]},
    ])
    service = AIService(provider)

    progress = []
    result = service.generate_semantic_values(
        description="Revision description",
        mode="UNIQUE",
        count=60,
        on_progress=progress.append,
    )

    assert len(result) == 60
    assert len({value.casefold() for value in result}) == 60
    assert len(provider.calls) == 3

    # First call requests 30. A 50% yield causes the next batch to grow.
    assert provider.calls[0]["count"] == 30
    assert provider.calls[1]["count"] == 60
    assert provider.calls[2]["count"] <= 60

    assert provider.calls[1]["exclude_values"] == result[:15]


def test_continuous_reconciliation_filters_duplicates_across_calls():
    provider = ScriptedProvider([
        {"values": ["Alpha", "Beta"]},
        {"values": ["alpha", "Gamma"]},
    ])
    service = AIService(
        provider,
        semantic_batch_size=2,
        semantic_max_adaptive_batch_size=4,
    )

    result = service.generate_semantic_values(
        description="Revision description",
        mode="UNIQUE",
        count=3,
    )

    assert result == ["Alpha", "Beta", "Gamma"]
    assert len(provider.calls) == 2
    assert provider.calls[1]["exclude_values"] == ["Alpha", "Beta"]


def test_continuous_reconciliation_stops_after_stalled_calls():
    provider = ScriptedProvider([
        {"values": []},
        {"values": []},
        {"values": ["Must not be requested"]},
    ])
    service = AIService(provider)

    with pytest.raises(RuntimeError, match="2 consecutive calls"):
        service.generate_semantic_values(
            description="Revision description",
            mode="UNIQUE",
            count=10,
        )

    assert len(provider.calls) == 2


def test_continuous_reconciliation_can_continue_beyond_five_calls():
    responses = [
        {"values": [f"Value {i}"]}
        for i in range(7)
    ]
    provider = ScriptedProvider(responses)
    service = AIService(
        provider,
        semantic_batch_size=1,
        semantic_max_adaptive_batch_size=1,
        semantic_retry_overhead=0,
    )

    result = service.generate_semantic_values(
        description="Revision description",
        mode="UNIQUE",
        count=7,
    )

    assert len(result) == 7
    assert len(provider.calls) == 7


def test_progress_reports_calls_and_dynamic_estimate():
    provider = ScriptedProvider([
        {"values": ["Alpha", "Beta"]},
        {"values": ["Gamma"]},
    ])
    service = AIService(
        provider,
        semantic_batch_size=2,
        semantic_max_adaptive_batch_size=2,
    )

    events = []
    result = service.generate_semantic_values(
        description="Revision description",
        mode="UNIQUE",
        count=3,
        on_progress=events.append,
    )

    assert result == ["Alpha", "Beta", "Gamma"]

    completed = [event for event in events if event["status"] == "COMPLETED"]
    assert completed[-1]["calls_completed"] == 2
    assert completed[-1]["total_unique_count"] == 3
    assert completed[-1]["remaining_count"] == 0
    assert completed[-1]["estimated_calls_remaining"] == 0


def test_vocabulary_generation_preserves_existing_provider_behavior():
    provider = ScriptedProvider([])
    service = AIService(provider)

    result = service.generate_semantic_values(
        description="Country name",
        mode="VOCABULARY",
        count=1,
    )

    assert result == ["VOCABULARY"]


def test_invalid_coordinator_configuration_is_rejected():
    with pytest.raises(ValueError, match="positive integer"):
        AIService(ScriptedProvider([]), semantic_max_stalled_calls=0)

    with pytest.raises(ValueError, match="cannot be smaller"):
        AIService(
            ScriptedProvider([]),
            semantic_batch_size=30,
            semantic_max_adaptive_batch_size=20,
        )
