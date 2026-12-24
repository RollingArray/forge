import json

import pytest

from app.services.ollama.provider import OllamaAIProvider


def _provider(
    monkeypatch,
    responses,
    thinking_level="low",
    keep_alive="30m",
):
    class FakeResponse:
        def __init__(self, content):
            self.content = content.encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return self.content

    calls = []

    def fake_urlopen(request, timeout):
        calls.append(json.loads(request.data.decode()))
        return FakeResponse(
            json.dumps(
                {
                    "message": {
                        "content": json.dumps(
                            {"values": responses.pop(0)}
                        )
                    }
                }
            )
        )

    monkeypatch.setattr(
        "app.services.ollama.provider.urlopen",
        fake_urlopen,
    )

    from app.services.ollama.provider import AIConfiguration

    return OllamaAIProvider(
        AIConfiguration(
            provider="ollama",
            base_url="http://localhost:11434",
            model="gpt-oss:20b",
            thinking_level=thinking_level,
            keep_alive=keep_alive,
            capability_timeout_seconds=2.0,
            generation_timeout_seconds=180.0,
        )
    ), calls


def test_get_status_uses_configured_capability_timeout(monkeypatch):
    class FakeResponse:
        def __init__(self, content):
            self.content = content.encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return self.content

    calls = []

    def fake_urlopen(request, timeout):
        calls.append((request.full_url, timeout))
        return FakeResponse(
            json.dumps(
                {"models": [{"name": "gpt-oss:20b"}]}
            )
        )

    monkeypatch.setattr(
        "app.services.ollama.provider.urlopen",
        fake_urlopen,
    )

    from app.services.ollama.provider import AIConfiguration

    provider = OllamaAIProvider(
        AIConfiguration(
            provider="ollama",
            base_url="http://localhost:11434",
            model="gpt-oss:20b",
            capability_timeout_seconds=10.0,
            generation_timeout_seconds=300.0,
        )
    )

    status = provider.get_status()

    assert status.available is True
    assert calls == [
        ("http://localhost:11434/api/tags", 10.0)
    ]


def test_semantic_generation_uses_configured_ollama_settings(monkeypatch):
    provider, calls = _provider(monkeypatch, [["Alpha"]])

    result = provider.generate_semantic_values(
        description="Aerospace product name",
        mode="UNIQUE",
        count=1,
    )

    assert result == ["Alpha"]
    assert len(calls) == 1
    assert calls[0]["think"] == "low"
    assert calls[0]["keep_alive"] == "30m"


def test_semantic_generation_supports_ollama_setting_overrides(monkeypatch):
    provider, calls = _provider(
        monkeypatch,
        [["Alpha"]],
        thinking_level="medium",
        keep_alive="5m",
    )

    result = provider.generate_semantic_values(
        description="Aerospace product name",
        mode="UNIQUE",
        count=1,
    )

    assert result == ["Alpha"]
    assert len(calls) == 1
    assert calls[0]["think"] == "medium"
    assert calls[0]["keep_alive"] == "5m"


def test_semantic_generation_trims_excess_values(monkeypatch):
    values = [f"Product {i}" for i in range(53)]

    provider, calls = _provider(monkeypatch, [values])

    result = provider.generate_semantic_values(
        description="Realistic aerospace product name.",
        mode="UNIQUE",
        count=50,
    )

    assert len(result) == 50
    assert result == values[:50]
    assert len(calls) == 1


def test_semantic_generation_refills_missing_values(monkeypatch):
    first = [f"Product {i}" for i in range(49)]
    refill = ["Product 49"]

    provider, calls = _provider(monkeypatch, [first, refill])

    result = provider.generate_semantic_values(
        description="Realistic aerospace product name.",
        mode="UNIQUE",
        count=50,
    )

    assert len(result) == 50
    assert result == [*first, *refill]
    assert len(calls) == 2
    assert "Count: 1" in calls[1]["messages"][1]["content"]


def test_semantic_generation_excludes_previously_persisted_values(monkeypatch):
    provider, calls = _provider(
        monkeypatch,
        [[
            "product 0",
            " Product 1 ",
            "Product 2",
            "Product 3",
        ]],
    )

    result = provider.generate_semantic_values(
        description="Realistic aerospace product name.",
        mode="UNIQUE",
        count=2,
        exclude_values=[" Product 0 ", "PRODUCT 1"],
    )

    assert result == ["Product 2", "Product 3"]
    assert len(calls) == 1

    prompt = calls[0]["messages"][1]["content"]
    assert "Previously generated values (do not repeat):" in prompt
    assert json.loads(prompt.split(
        "Previously generated values (do not repeat):\n", 1
    )[1]) == ["Product 0", "PRODUCT 1"]


def test_semantic_generation_refills_after_exclusions_and_duplicates(monkeypatch):
    provider, calls = _provider(
        monkeypatch,
        [
            ["existing", "Alpha", " alpha "],
            ["Beta", "Gamma"],
        ],
    )

    result = provider.generate_semantic_values(
        description="Realistic aerospace product name.",
        mode="UNIQUE",
        count=3,
        exclude_values=["Existing"],
    )

    assert result == ["Alpha", "Beta", "Gamma"]
    assert len(calls) == 2

    second_prompt = calls[1]["messages"][1]["content"]
    assert "Count: 2" in second_prompt
    assert "Previously generated values (do not repeat):" in second_prompt
    assert json.loads(second_prompt.split(
        "Previously generated values (do not repeat):\n", 1
    )[1]) == ["Existing", "Alpha"]

def _refinement_provider(monkeypatch, refinement_response):
    class FakeResponse:
        def __init__(self, content):
            self.content = content.encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return self.content

    calls = []

    def fake_urlopen(request, timeout):
        calls.append(json.loads(request.data.decode()))
        return FakeResponse(
            json.dumps(
                {
                    "message": {
                        "content": json.dumps(refinement_response),
                    }
                }
            )
        )

    monkeypatch.setattr(
        "app.services.ollama.provider.urlopen",
        fake_urlopen,
    )

    from app.services.ollama.provider import AIConfiguration

    provider = OllamaAIProvider(
        AIConfiguration(
            provider="ollama",
            base_url="http://localhost:11434",
            model="gpt-oss:20b",
            capability_timeout_seconds=2.0,
            generation_timeout_seconds=180.0,
        )
    )
    return provider, calls


def _valid_refinement_response(question):
    return {
        "refined_prompt": "Generate realistic aerospace products.",
        "completeness_status": "NEEDS_REVIEW",
        "summary": "The domain is understood but needs clarification.",
        "understood_requirements": ["Aerospace products"],
        "assumptions": [],
        "open_questions": [question],
        "missing_requirements": ["Product quantity"],
    }


def test_prompt_refinement_preserves_recommendation_and_rationale(monkeypatch):
    provider, calls = _refinement_provider(
        monkeypatch,
        _valid_refinement_response(
            {
                "id": "product-quantity",
                "question": "How many products are required?",
        "answer_type": "integer",
        "options": [],
                "answer_type": "integer",
                "options": [],
                "suggested_answer": "Generate 1000 products.",
                "recommendation_rationale": (
                    "A starting population helps evaluate the initial model."
                ),
                "required": True,
            }
        ),
    )

    result = provider.refine_specification_prompt(
        "Generate aerospace product data."
    )

    question = result.open_questions[0]
    assert question.suggested_answer == "Generate 1000 products."
    assert question.recommendation_rationale == (
        "A starting population helps evaluate the initial model."
    )
    assert question.required is True

    question_schema = calls[0]["format"]["properties"]["open_questions"]["items"]
    assert "recommendation_rationale" in question_schema["properties"]
    assert "recommendation_rationale" in question_schema["required"]


def test_prompt_refinement_allows_missing_recommendation(monkeypatch):
    provider, _ = _refinement_provider(
        monkeypatch,
        _valid_refinement_response(
            {
                "id": "product-quantity",
                "question": "How many products are required?",
        "answer_type": "integer",
        "options": [],
                "answer_type": "integer",
                "options": [],
                "suggested_answer": None,
                "recommendation_rationale": None,
                "required": True,
            }
        ),
    )

    result = provider.refine_specification_prompt(
        "Generate aerospace product data."
    )

    question = result.open_questions[0]
    assert question.suggested_answer is None
    assert question.recommendation_rationale is None


@pytest.mark.parametrize(
    ("field", "invalid_value", "error_message"),
    [
        (
            "suggested_answer",
            1000,
            "invalid suggested answer",
        ),
        (
            "recommendation_rationale",
            {"reason": "not a string"},
            "invalid recommendation rationale",
        ),
    ],
)
def test_prompt_refinement_rejects_invalid_recommendation_fields(
    monkeypatch,
    field,
    invalid_value,
    error_message,
):
    question = {
        "id": "product-quantity",
        "question": "How many products are required?",
        "answer_type": "integer",
        "options": [],
        "suggested_answer": "Generate 1000 products.",
        "recommendation_rationale": "A starting point for testing.",
        "required": True,
    }
    question[field] = invalid_value

    provider, _ = _refinement_provider(
        monkeypatch,
        _valid_refinement_response(question),
    )

    with pytest.raises(RuntimeError, match=error_message):
        provider.refine_specification_prompt(
            "Generate aerospace product data."
        )

def _valid_refinement_question(**overrides):
    question = {
        "id": "product-quantity",
        "question": "How many products are required?",
        "answer_type": "integer",
        "options": [],
        "suggested_answer": "Generate 1000 products.",
        "recommendation_rationale": "A useful initial population.",
        "required": True,
    }
    question.update(overrides)
    return question


@pytest.mark.parametrize(
    "prompt",
    ["", "   ", "x" * 20001],
)
def test_prompt_refinement_rejects_invalid_input(monkeypatch, prompt):
    provider, calls = _refinement_provider(
        monkeypatch,
        _valid_refinement_response(_valid_refinement_question()),
    )

    with pytest.raises(ValueError):
        provider.refine_specification_prompt(prompt)

    assert calls == []


def test_prompt_refinement_strips_input_and_uses_configured_model(monkeypatch):
    provider, calls = _refinement_provider(
        monkeypatch,
        _valid_refinement_response(_valid_refinement_question()),
    )

    provider.refine_specification_prompt("  Generate aerospace data.  ")

    assert calls[0]["model"] == "gpt-oss:20b"
    assert json.loads(calls[0]["messages"][1]["content"]) == {
        "user_input": "Generate aerospace data."
    }
    assert calls[0]["stream"] is False


@pytest.mark.parametrize(
    "invalid_response",
    [
        [],
        None,
        {},
    ],
)
def test_prompt_refinement_rejects_invalid_response_structure(
    monkeypatch,
    invalid_response,
):
    provider, _ = _refinement_provider(monkeypatch, invalid_response)

    with pytest.raises(RuntimeError, match="invalid prompt refinement structure"):
        provider.refine_specification_prompt("Generate aerospace data.")


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("refined_prompt", " ", "empty refined prompt"),
        ("completeness_status", "UNKNOWN", "invalid completeness status"),
        ("summary", "", "invalid refinement summary"),
        ("understood_requirements", ["valid", 123], "invalid understood requirements"),
        ("assumptions", "not a list", "invalid assumptions"),
        ("missing_requirements", [None], "invalid missing requirements"),
        ("open_questions", "not a list", "invalid refinement questions"),
    ],
)
def test_prompt_refinement_rejects_invalid_response_fields(
    monkeypatch,
    field,
    value,
    error,
):
    response = _valid_refinement_response(_valid_refinement_question())
    response[field] = value
    provider, _ = _refinement_provider(monkeypatch, response)

    with pytest.raises(RuntimeError, match=error):
        provider.refine_specification_prompt("Generate aerospace data.")


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"id": ""}, "invalid question id"),
        ({"question": " "}, "invalid question"),
        ({"answer_type": "currency"}, "invalid question answer type"),
        ({"options": ["Yes", 1]}, "invalid question options"),
        ({"options": ["", "Yes"]}, "invalid question options"),
        ({"options": ["Yes", "Yes"]}, "duplicate or excessive question options"),
        ({"answer_type": "yes_no", "options": ["Yes"]}, "yes/no questions must use Yes and No"),
        ({"answer_type": "operator", "options": []}, "invalid comparison operator options"),
        ({"answer_type": "operator", "options": ["=" , "INVALID"]}, "invalid comparison operator options"),
        ({"answer_type": "choice", "options": []}, "choice questions must provide options"),
        ({"answer_type": "integer", "options": ["1", "2"]}, "options for an answer type"),
        ({"suggested_answer": 1000}, "invalid suggested answer"),
        ({"recommendation_rationale": {"reason": "invalid"}}, "invalid recommendation rationale"),
        ({"required": "true"}, "invalid question flag"),
    ],
)
def test_prompt_refinement_rejects_invalid_question_options(
    monkeypatch,
    overrides,
    error,
):
    question = _valid_refinement_question(**overrides)
    response = _valid_refinement_response(question)
    provider, _ = _refinement_provider(monkeypatch, response)

    with pytest.raises(RuntimeError, match=error):
        provider.refine_specification_prompt("Generate aerospace data.")


def test_prompt_refinement_rejects_duplicate_question_ids(monkeypatch):
    first = _valid_refinement_question()
    second = _valid_refinement_question(
        question="Which product category should be generated?"
    )
    response = _valid_refinement_response(first)
    response["open_questions"] = [first, second]

    provider, _ = _refinement_provider(monkeypatch, response)

    with pytest.raises(RuntimeError, match="duplicate question ids"):
        provider.refine_specification_prompt("Generate aerospace data.")

def _whole_specification_response(specification):
    return {
        "message": "Specification proposal prepared.",
        "specification": specification,
        "assumptions": [],
        "reasoning": "Mapped the supplied requirements to the canonical model.",
    }


def _valid_whole_specification(population_count=None):
    entity = {
        "name": "PRODUCT",
        "description": "Product records",
        "fields": [
            {
                "name": "PRODUCT_ID",
                "type": "IDENTIFIER",
                "identity": {"strategy": "SEQUENTIAL_ID"},
            }
        ],
        "identity": {"fields": ["PRODUCT_ID"]},
        "population": (
            {"count": population_count, "scaling": "SCALABLE"}
            if population_count is not None
            else {"scaling": "SCALABLE"}
        ),
    }
    return {
        "version": "1.0",
        "vocabulary_version": "1.0",
        "model": {"name": "PRODUCT_MODEL", "description": "Product model"},
        "generation": {"seed": 42, "scenario": "NORMAL"},
        "entities": [entity],
        "relationships": [],
        "foreign_keys": [],
        "constraints": [],
        "dependencies": [],
        "statistical_behavior": [],
        "scenarios": [],
    }


def _whole_specification_provider(monkeypatch, responses):
    class FakeResponse:
        def __init__(self, content):
            self.content = content.encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return self.content

    calls = []

    def fake_urlopen(request, timeout):
        calls.append(json.loads(request.data.decode()))
        response = responses.pop(0)
        return FakeResponse(
            json.dumps(
                {"message": {"content": json.dumps(response)}}
            )
        )

    monkeypatch.setattr(
        "app.services.ollama.provider.urlopen",
        fake_urlopen,
    )

    from app.services.ollama.provider import AIConfiguration

    provider = OllamaAIProvider(
        AIConfiguration(
            provider="ollama",
            base_url="http://localhost:11434",
            model="gpt-oss:20b",
            capability_timeout_seconds=2.0,
            generation_timeout_seconds=180.0,
        )
    )
    return provider, calls


def test_whole_specification_validates_without_population(
    monkeypatch,
):
    specification = _valid_whole_specification()
    provider, calls = _whole_specification_provider(
        monkeypatch,
        [_whole_specification_response(specification)],
    )

    validation_calls = []
    planning_calls = []

    from app.services.generation.planning.planner import GenerationPlanner

    monkeypatch.setattr(
        GenerationPlanner,
        "validate_generation_configuration",
        lambda self, value: validation_calls.append(value),
    )
    monkeypatch.setattr(
        GenerationPlanner,
        "build",
        lambda self, value: planning_calls.append(value),
    )

    result = provider.propose_whole_specification(
        prompt="Create a product model.",
        canonical_version="1.0",
        vocabulary_version="1.0",
    )

    assert result.status == "PROPOSE"
    assert len(calls) == 1
    assert validation_calls == []
    assert planning_calls == []


def test_whole_specification_does_not_retry_invalid_configuration(
    monkeypatch,
):
    invalid_specification = _valid_whole_specification()
    invalid_specification["entities"][0]["fields"][0]["identity"] = {
        "strategy": "UNSUPPORTED_STRATEGY"
    }

    provider, calls = _whole_specification_provider(
        monkeypatch,
        [_whole_specification_response(invalid_specification)],
    )

    from app.services.generation.planning.planner import (
        GenerationPlanner,
        GenerationPlanningError,
    )

    validation_calls = []

    def validate(self, value):
        validation_calls.append(value)
        raise GenerationPlanningError(
            "Invalid generation configuration for "
            "PRODUCT.PRODUCT_ID: IDENTIFIER requires SEQUENTIAL_ID."
        )

    monkeypatch.setattr(
        GenerationPlanner,
        "validate_generation_configuration",
        validate,
    )
    monkeypatch.setattr(
        GenerationPlanner,
        "build",
        lambda self, value: pytest.fail(
            "Full planning must not run when validation fails."
        ),
    )

    result = provider.propose_whole_specification(
        prompt="Create a product model.",
        canonical_version="1.0",
        vocabulary_version="1.0",
    )

    assert result.status == "PROPOSE"
    assert (
        result.specification["entities"][0]["fields"][0]["identity"]["strategy"]
        == "SEQUENTIAL_ID"
    )
    assert result.specification["entities"][0]["population"] == {
        "scaling": "SCALABLE",
        "count": 100,
    }
    assert len(calls) == 1
    assert len(validation_calls) == 0
    assert calls[0]["options"] == {
        "temperature": 0,
        "top_p": 1,
        "seed": 42,
    }
    assert "status" not in calls[0]["format"]["properties"]
    assert "clarification_questions" not in calls[0]["format"]["properties"]


def test_whole_specification_runs_full_planning_with_population(
    monkeypatch,
):
    specification = _valid_whole_specification(population_count=100)
    provider, _ = _whole_specification_provider(
        monkeypatch,
        [_whole_specification_response(specification)],
    )

    validation_calls = []
    planning_calls = []

    from app.services.generation.planning.planner import GenerationPlanner

    monkeypatch.setattr(
        GenerationPlanner,
        "validate_generation_configuration",
        lambda self, value: validation_calls.append(value),
    )
    monkeypatch.setattr(
        GenerationPlanner,
        "build",
        lambda self, value: planning_calls.append(value),
    )

    result = provider.propose_whole_specification(
        prompt="Create 100 product records.",
        canonical_version="1.0",
        vocabulary_version="1.0",
    )

    assert result.status == "PROPOSE"
    assert validation_calls == []
    assert planning_calls == []


def test_real_generation_configuration_validation_rejects_invalid_field_without_population():
    from app.services.generation.planning.planner import (
        GenerationPlanner,
        GenerationPlanningError,
    )

    specification = _valid_whole_specification()
    specification["entities"][0]["fields"][0]["identity"] = {
        "strategy": "UNSUPPORTED_STRATEGY"
    }

    with pytest.raises(
        GenerationPlanningError,
        match="IDENTIFIER requires SEQUENTIAL_ID",
    ):
        GenerationPlanner().validate_generation_configuration(specification)


def test_vocabulary_refill_excludes_previously_generated_values(monkeypatch):
    first = [f"Country {i}" for i in range(49)]
    refill = ["Country 48", "Country 49"]

    provider, calls = _provider(monkeypatch, [first, refill])

    result = provider.generate_semantic_values(
        description="Country name",
        mode="VOCABULARY",
        count=50,
    )

    assert len(result) == 50
    assert len({value.casefold() for value in result}) == 50
    assert len(calls) == 2

    second_prompt = calls[1]["messages"][1]["content"]
    assert "Previously generated values (do not repeat):" in second_prompt

    previous = json.loads(
        second_prompt.split("Previously generated values (do not repeat):\n", 1)[1]
    )
    assert previous == first


def test_vocabulary_generation_deduplicates_case_insensitively(monkeypatch):
    provider, calls = _provider(
        monkeypatch,
        [
            ["India", "Germany", "india", "France"],
            ["INDIA", "Japan", "Brazil"],
        ],
    )

    result = provider.generate_semantic_values(
        description="Country name",
        mode="VOCABULARY",
        count=5,
    )

    assert result == ["India", "Germany", "France", "Japan", "Brazil"]
    assert len(calls) == 2


def test_vocabulary_generation_honors_previous_values(monkeypatch):
    provider, calls = _provider(
        monkeypatch,
        [["india", "France", "Japan"]],
    )

    result = provider.generate_semantic_values(
        description="Country name",
        mode="VOCABULARY",
        count=2,
        exclude_values=["India"],
    )

    assert result == ["France", "Japan"]
    assert len(calls) == 1



def test_semantic_generation_uses_actual_count_below_batch_limit(monkeypatch):
    values = [f"Description {i}" for i in range(10)]
    provider, calls = _provider(monkeypatch, [values])

    result = provider.generate_semantic_values(
        description="Revision description",
        mode="UNIQUE",
        count=10,
    )

    assert result == values
    assert len(calls) == 1
    assert "Count: 10" in calls[0]["messages"][1]["content"]


def test_semantic_generation_supports_411_values_across_batches(monkeypatch):
    expected = [f"Revision description {i}" for i in range(411)]
    responses = [
        expected[start:start + 30]
        for start in range(0, len(expected), 30)
    ]

    provider, calls = _provider(monkeypatch, responses)

    result = provider.generate_semantic_values(
        description="Aerospace product revision description",
        mode="UNIQUE",
        count=411,
    )

    requested_counts = [
        int(
            call["messages"][1]["content"]
            .split("Count: ", 1)[1]
            .splitlines()[0]
        )
        for call in calls
    ]

    assert result == expected
    assert len(result) == 411
    assert len(calls) == 14
    assert requested_counts == [30] * 13 + [21]


def test_semantic_generation_retries_empty_batch(monkeypatch):
    provider, calls = _provider(
        monkeypatch,
        [
            [],
            ["Alpha", "Beta"],
        ],
    )

    result = provider.generate_semantic_values(
        description="Revision description",
        mode="UNIQUE",
        count=2,
    )

    assert result == ["Alpha", "Beta"]
    assert len(calls) == 2


def test_semantic_generation_returns_empty_partial_result_after_bounded_retries(
    monkeypatch,
):
    provider, calls = _provider(
        monkeypatch,
        [[] for _ in range(6)],
    )

    result = provider.generate_semantic_values(
        description="Revision description",
        mode="UNIQUE",
        count=10,
    )

    assert result == []
    assert len(calls) == 6


def test_semantic_generation_preserves_partial_unique_values_after_exhaustion(
    monkeypatch,
):
    responses = [
        [f"Revision {index}"]
        for index in range(6)
    ]
    provider, calls = _provider(monkeypatch, responses)

    result = provider.generate_semantic_values(
        description="Revision description",
        mode="UNIQUE",
        count=10,
    )

    assert result == [f"Revision {index}" for index in range(6)]
    assert len(calls) == 6


def test_semantic_generation_honors_explicit_attempt_limit(monkeypatch):
    provider, calls = _provider(
        monkeypatch,
        [["Alpha"], ["Beta"], ["Gamma"]],
    )

    result = provider.generate_semantic_values(
        description="Revision description",
        mode="UNIQUE",
        count=10,
        attempt_limit=2,
    )

    assert result == ["Alpha", "Beta"]
    assert len(calls) == 2


def test_vocabulary_generation_still_raises_after_exhaustion(monkeypatch):
    provider, calls = _provider(
        monkeypatch,
        [[] for _ in range(6)],
    )

    with pytest.raises(
        RuntimeError,
        match="after 6 attempts: requested 10, collected 0",
    ):
        provider.generate_semantic_values(
            description="Country name",
            mode="VOCABULARY",
            count=10,
        )

    assert len(calls) == 6


def test_large_unique_generation_adapts_batch_size_to_observed_yield(
    monkeypatch,
):
    first_batch = (
        [f"Product {index}" for index in range(15)]
        + [f" product {index} " for index in range(15)]
    )
    second_batch = [
        f"Product {index}"
        for index in range(15, 75)
    ]
    third_batch = [
        f"Product {index}"
        for index in range(75, 100)
    ]

    provider, calls = _provider(
        monkeypatch,
        [first_batch, second_batch, third_batch],
    )

    result = provider.generate_semantic_values(
        description="Realistic aerospace product revision descriptions.",
        mode="UNIQUE",
        count=100,
    )

    assert len(result) == 100
    assert len({value.casefold() for value in result}) == 100
    assert len(calls) == 3

    first_prompt = calls[0]["messages"][1]["content"]
    second_prompt = calls[1]["messages"][1]["content"]
    third_prompt = calls[2]["messages"][1]["content"]

    assert "Count: 30" in first_prompt
    assert "Count: 60" in second_prompt
    assert "Count: 25" in third_prompt

    assert "Product 0" in second_prompt
    assert "Product 14" in third_prompt


def test_unique_system_prompt_explicitly_excludes_previous_batches(
    monkeypatch,
):
    provider, calls = _provider(
        monkeypatch,
        [[f"Product {index}" for index in range(100)]],
    )

    provider.generate_semantic_values(
        description="Realistic aerospace product names.",
        mode="UNIQUE",
        count=100,
    )

    system_prompt = calls[0]["messages"][0]["content"]

    assert "When previously generated values are supplied, never repeat them." in (
        system_prompt
    )
    assert "capitalization or surrounding whitespace" in system_prompt
    assert "genuinely different" in system_prompt


# ---------------------------------------------------------------------------
# Field proposal characterization tests
# ---------------------------------------------------------------------------

def _field_proposal_provider(monkeypatch, response):
    class FakeResponse:
        def __init__(self, content):
            self.content = content.encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return self.content

    calls = []

    def fake_urlopen(request, timeout):
        calls.append((request, timeout))
        return FakeResponse(json.dumps({
            "message": {"content": json.dumps(response)}
        }))

    monkeypatch.setattr(
        "app.services.ollama.provider.urlopen",
        fake_urlopen,
    )

    from app.services.ollama.provider import AIConfiguration

    provider = OllamaAIProvider(
        AIConfiguration(
            provider="ollama",
            base_url="http://localhost:11434",
            model="gpt-oss:20b",
            capability_timeout_seconds=2.0,
            generation_timeout_seconds=180.0,
        )
    )
    return provider, calls


def _valid_field_proposal_response(**overrides):
    response = {
        "status": "PROPOSE",
        "message": "Field proposal prepared.",
        "proposal": {
            "name": "PRODUCT_ID",
            "type": "IDENTIFIER",
            "identity": {"strategy": "SEQUENTIAL_ID"},
            "generation": None,
        },
    }
    response.update(overrides)
    return response


def test_field_proposal_create_normalizes_input_and_builds_request(monkeypatch):
    provider, calls = _field_proposal_provider(
        monkeypatch, _valid_field_proposal_response()
    )

    result = provider.propose_field(
        " create ",
        " PRODUCT ",
        " Add a product identifier ",
    )

    assert result.status == "PROPOSE"
    assert result.message == "Field proposal prepared."
    assert result.proposal == {
        "name": "PRODUCT_ID",
        "type": "IDENTIFIER",
        "identity": {"strategy": "SEQUENTIAL_ID"},
        "generation": None,
    }

    request, timeout = calls[0]
    payload = json.loads(request.data.decode())

    assert request.full_url == "http://localhost:11434/api/chat"
    assert timeout == 180.0
    assert payload["model"] == "gpt-oss:20b"
    assert payload["stream"] is False
    assert payload["format"]["properties"]["proposal"]["properties"]["type"]["enum"] == [
        "IDENTIFIER",
        "STRING",
        "INTEGER",
        "DECIMAL",
        "BOOLEAN",
        "CATEGORICAL",
    ]
    assert json.loads(payload["messages"][1]["content"]) == {
        "mode": "CREATE",
        "entity_name": "PRODUCT",
        "request": "Add a product identifier",
    }


def test_field_proposal_edit_includes_existing_field(monkeypatch):
    provider, calls = _field_proposal_provider(
        monkeypatch, _valid_field_proposal_response()
    )
    existing_field = {
        "name": "PRODUCT_CODE",
        "type": "STRING",
    }

    provider.propose_field(
        "EDIT",
        "PRODUCT",
        "Change the field to an identifier",
        existing_field=existing_field,
    )

    payload = json.loads(calls[0][0].data.decode())
    user_payload = json.loads(payload["messages"][1]["content"])

    assert user_payload == {
        "mode": "EDIT",
        "entity_name": "PRODUCT",
        "request": "Change the field to an identifier",
        "existing_field": existing_field,
    }


@pytest.mark.parametrize(
    ("mode", "entity_name", "field_request", "existing_field", "message"),
    [
        ("DELETE", "PRODUCT", "Add an ID", None, "mode must be CREATE or EDIT"),
        ("CREATE", " ", "Add an ID", None, "requires an entity name"),
        ("CREATE", "PRODUCT", " ", None, "requires a user request"),
        ("EDIT", "PRODUCT", "Change ID", None, "require an existing field"),
    ],
)
def test_field_proposal_rejects_invalid_input(
    monkeypatch, mode, entity_name, field_request, existing_field, message
):
    provider, calls = _field_proposal_provider(
        monkeypatch, _valid_field_proposal_response()
    )

    with pytest.raises(ValueError, match=message):
        provider.propose_field(
            mode, entity_name, field_request, existing_field=existing_field
        )

    assert calls == []


@pytest.mark.parametrize("status", ["CLARIFY", "UNSUPPORTED"])
def test_field_proposal_supports_non_proposal_statuses(monkeypatch, status):
    provider, _ = _field_proposal_provider(
        monkeypatch,
        {
            "status": status,
            "message": "More information is required.",
            "proposal": None,
        },
    )

    result = provider.propose_field("CREATE", "PRODUCT", "Add a field")

    assert result.status == status
    assert result.message == "More information is required."
    assert result.proposal is None


@pytest.mark.parametrize(
    ("response", "error"),
    [
        (
            {"status": "INVALID", "message": "Message", "proposal": None},
            "invalid field proposal status",
        ),
        (
            {"status": "CLARIFY", "message": " ", "proposal": None},
            "missing a valid message",
        ),
        (
            {"status": "CLARIFY", "message": "Clarify", "proposal": {}},
            "proposal for a non-proposal status",
        ),
        (
            {"status": "PROPOSE", "message": "Ready", "proposal": None},
            "missing a proposal",
        ),
        (
            {
                "status": "PROPOSE",
                "message": "Ready",
                "proposal": {
                    "name": "PRODUCT_ID",
                    "type": "UNKNOWN",
                    "identity": None,
                    "generation": None,
                },
            },
            "unsupported field type",
        ),
    ],
)
def test_field_proposal_rejects_invalid_responses(
    monkeypatch, response, error
):
    provider, _ = _field_proposal_provider(monkeypatch, response)

    with pytest.raises(RuntimeError, match=error):
        provider.propose_field("CREATE", "PRODUCT", "Add a field")


@pytest.mark.parametrize(
    ("parameters", "error"),
    [
        (None, "requires parameters"),
        ({}, "requires a valid description"),
        (
            {"description": "A product description", "mode": "INVALID"},
            "requires mode",
        ),
    ],
)
def test_field_proposal_validates_semantic_generation_metadata(
    monkeypatch, parameters, error
):
    response = _valid_field_proposal_response()
    response["proposal"]["type"] = "STRING"
    response["proposal"]["generation"] = {
        "strategy": "SEMANTIC",
        "generator": "SEMANTIC",
        "parameters": parameters,
    }
    provider, _ = _field_proposal_provider(monkeypatch, response)

    with pytest.raises(RuntimeError, match=error):
        provider.propose_field("CREATE", "PRODUCT", "Add a field")


def test_field_proposal_translates_network_errors(monkeypatch):
    from urllib.error import URLError

    provider, _ = _field_proposal_provider(
        monkeypatch, _valid_field_proposal_response()
    )

    def fail_urlopen(request, timeout):
        raise URLError("connection refused")

    monkeypatch.setattr(
        "app.services.ollama.provider.urlopen",
        fail_urlopen,
    )

    with pytest.raises(RuntimeError, match="could not reach"):
        provider.propose_field("CREATE", "PRODUCT", "Add a field")
# ---------------------------------------------------------------------------
# Whole specification characterization tests
# ---------------------------------------------------------------------------

def test_whole_specification_normalizes_identifier_and_foreign_key(monkeypatch):
    specification = _valid_whole_specification()

    specification["generation"] = {}
    field = specification["entities"][0]["fields"][0]
    field["identity"] = None
    field["generation"] = {"strategy": "SEQUENTIAL"}
    specification["foreign_keys"] = [
        {
            "name": "ORDER_PRODUCT_FK",
            "source": "ORDER.PRODUCT_ID",
            "target": "PRODUCT.PRODUCT_ID",
            "fields": ["PRODUCT_ID"],
        }
    ]

    provider, _ = _whole_specification_provider(
        monkeypatch, [_whole_specification_response(specification)]
    )

    result = provider.propose_whole_specification(
        "Create a product model.", "1.0", "1.0"
    )

    normalized = result.specification
    normalized_field = normalized["entities"][0]["fields"][0]

    assert normalized["generation"]["seed"] == 42
    assert normalized["generation"]["scenario"] == "NORMAL"
    assert normalized_field["identity"] == {"strategy": "SEQUENTIAL_ID"}
    assert "generation" not in normalized_field
    assert normalized["foreign_keys"] == [
        {
            "name": "ORDER_PRODUCT_FK",
            "source": {"entity": "ORDER", "fields": ["PRODUCT_ID"]},
            "target": {"entity": "PRODUCT", "fields": ["PRODUCT_ID"]},
        }
    ]
    assert any("generation.seed = 42" in item for item in result.assumptions)
    assert any("generation.scenario = NORMAL" in item for item in result.assumptions)


@pytest.mark.parametrize(
    ("prompt", "canonical_version", "vocabulary_version"),
    [
        (" ", "1.0", "1.0"),
        ("Create a model", "", "1.0"),
        ("Create a model", "1.0", " "),
    ],
)
def test_whole_specification_rejects_invalid_input_without_request(
    monkeypatch, prompt, canonical_version, vocabulary_version
):
    provider, calls = _whole_specification_provider(
        monkeypatch,
        [_whole_specification_response(_valid_whole_specification())],
    )

    with pytest.raises(ValueError):
        provider.propose_whole_specification(
            prompt, canonical_version, vocabulary_version
        )

    assert calls == []


@pytest.mark.parametrize(
    ("response", "error"),
    [
        (
            {
                "message": "Ready",
                "specification": None,
                "assumptions": [],
                "reasoning": "Reasoning",
            },
            "missing specification data",
        ),
        (
            {
                "message": "Ready",
                "specification": _valid_whole_specification(),
                "assumptions": "not a list",
                "reasoning": "Reasoning",
            },
            "invalid specification assumptions",
        ),
        (
            {
                "message": " ",
                "specification": _valid_whole_specification(),
                "assumptions": [],
                "reasoning": "Reasoning",
            },
            "invalid specification proposal message",
        ),
        (
            {
                "message": "Ready",
                "specification": _valid_whole_specification(),
                "assumptions": [],
                "reasoning": None,
            },
            "invalid specification proposal reasoning",
        ),
    ],
)
def test_whole_specification_rejects_invalid_response_fields(
    monkeypatch, response, error
):
    provider, _ = _whole_specification_provider(monkeypatch, [response])

    with pytest.raises(RuntimeError, match=error):
        provider.propose_whole_specification(
            "Create a product model.", "1.0", "1.0"
        )


@pytest.mark.parametrize(
    ("mutation", "error"),
    [
        (
            lambda value: value.update({"unexpected": True}),
            "unexpected specification keys",
        ),
        (
            lambda value: value.update({"version": "2.0"}),
            "unexpected canonical version",
        ),
        (
            lambda value: value.update({"vocabulary_version": "2.0"}),
            "unexpected vocabulary version",
        ),
        (
            lambda value: value.update({"model": []}),
            "invalid model metadata",
        ),
        (
            lambda value: value.update({"entities": {}}),
            "invalid 'entities' collection",
        ),
    ],
)
def test_whole_specification_rejects_noncanonical_specification(
    monkeypatch, mutation, error
):
    specification = _valid_whole_specification()
    mutation(specification)

    provider, _ = _whole_specification_provider(
        monkeypatch, [_whole_specification_response(specification)]
    )

    with pytest.raises(ValueError, match=error):
        provider.propose_whole_specification(
            "Create a product model.", "1.0", "1.0"
        )


def test_whole_specification_preserves_explicit_generation_defaults(monkeypatch):
    specification = _valid_whole_specification()
    specification["generation"] = {
        "seed": 987,
        "scenario": "STRESS",
    }

    provider, _ = _whole_specification_provider(
        monkeypatch, [_whole_specification_response(specification)]
    )

    result = provider.propose_whole_specification(
        "Create a product model.", "1.0", "1.0"
    )

    assert result.specification["generation"]["seed"] == 987
    assert result.specification["generation"]["scenario"] == "STRESS"
    assert not any(
        "generation.seed" in item or "generation.scenario" in item
        for item in result.assumptions
    )

def _proposal_provider(monkeypatch, proposal, *, transport_error=None):
    class FakeResponse:
        def __init__(self, content):
            self.content = content.encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return self.content

    calls = []

    def fake_urlopen(request, timeout):
        calls.append({
            "payload": json.loads(request.data.decode()),
            "timeout": timeout,
            "url": request.full_url,
        })
        if transport_error is not None:
            raise transport_error
        return FakeResponse(json.dumps({
            "message": {"content": json.dumps(proposal)}
        }))

    monkeypatch.setattr(
        "app.services.ollama.provider.urlopen",
        fake_urlopen,
    )

    from app.services.ollama.provider import AIConfiguration

    provider = OllamaAIProvider(
        AIConfiguration(
            provider="ollama",
            base_url="http://localhost:11434",
            model="gpt-oss:20b",
            capability_timeout_seconds=2.0,
            generation_timeout_seconds=180.0,
        )
    )
    return provider, calls


def test_propose_entity_returns_validated_proposal(monkeypatch):
    proposal = {
        "name": "WORK_CENTER",
        "description": "Manufacturing work centers",
        "population": 25,
        "reasoning": "Represents production work centers.",
    }
    provider, calls = _proposal_provider(monkeypatch, proposal)

    result = provider.propose_entity("Create work centers.")

    assert result.name == "WORK_CENTER"
    assert result.description == "Manufacturing work centers"
    assert result.population == 25
    assert result.reasoning == "Represents production work centers."
    assert len(calls) == 1
    assert calls[0]["url"] == "http://localhost:11434/api/chat"
    assert calls[0]["timeout"] == 180.0
    assert calls[0]["payload"]["messages"][1]["content"] == "Create work centers."


@pytest.mark.parametrize(
    ("proposal", "message"),
    [
        (
            {"name": "", "description": "Valid", "population": 1, "reasoning": "Valid"},
            "invalid name",
        ),
        (
            {"name": "VALID", "description": "", "population": 1, "reasoning": "Valid"},
            "invalid description",
        ),
        (
            {"name": "VALID", "description": "Valid", "population": True, "reasoning": "Valid"},
            "invalid population",
        ),
        (
            {"name": "VALID", "description": "Valid", "population": -1, "reasoning": "Valid"},
            "invalid population",
        ),
        (
            {"name": "VALID", "description": "Valid", "population": 1, "reasoning": ""},
            "invalid reasoning",
        ),
    ],
)
def test_propose_entity_rejects_invalid_proposal(monkeypatch, proposal, message):
    provider, _ = _proposal_provider(monkeypatch, proposal)

    with pytest.raises(RuntimeError, match=message):
        provider.propose_entity("Create an entity.")


def test_propose_entity_rejects_empty_prompt():
    provider, _ = _proposal_provider(
        pytest.MonkeyPatch(),
        {},
    )
    with pytest.raises(ValueError, match="must not be empty"):
        provider.propose_entity("  ")


def test_propose_entity_wraps_transport_failure(monkeypatch):
    provider, calls = _proposal_provider(
        monkeypatch,
        {},
        transport_error=OSError("connection refused"),
    )

    with pytest.raises(RuntimeError, match="could not reach"):
        provider.propose_entity("Create an entity.")
    assert len(calls) == 1


def test_suggest_data_model_returns_validated_proposal(monkeypatch):
    proposal = {
        "name": "AEROSPACE_MODEL",
        "description": "Aerospace manufacturing model",
        "suggested_tags": ["aerospace", "manufacturing"],
        "reasoning": "Captures core manufacturing concepts.",
    }
    provider, calls = _proposal_provider(monkeypatch, proposal)

    result = provider.suggest_data_model("Create an aerospace model.")

    assert result.name == "AEROSPACE_MODEL"
    assert result.description == "Aerospace manufacturing model"
    assert result.suggested_tags == ["aerospace", "manufacturing"]
    assert result.reasoning == "Captures core manufacturing concepts."
    assert len(calls) == 1
    assert calls[0]["url"] == "http://localhost:11434/api/chat"
    assert calls[0]["timeout"] == 180.0
    assert calls[0]["payload"]["messages"][1]["content"] == (
        "Create an aerospace model."
    )


@pytest.mark.parametrize(
    ("proposal", "message"),
    [
        (
            {"name": "", "description": "Valid", "suggested_tags": [], "reasoning": "Valid"},
            "valid name",
        ),
        (
            {"name": "VALID", "description": None, "suggested_tags": [], "reasoning": "Valid"},
            "valid description",
        ),
        (
            {"name": "VALID", "description": "Valid", "suggested_tags": "tag", "reasoning": "Valid"},
            "valid suggested tags",
        ),
        (
            {"name": "VALID", "description": "Valid", "suggested_tags": [""], "reasoning": "Valid"},
            "invalid suggested tags",
        ),
        (
            {"name": "VALID", "description": "Valid", "suggested_tags": [], "reasoning": None},
            "valid reasoning",
        ),
    ],
)
def test_suggest_data_model_rejects_invalid_proposal(
    monkeypatch, proposal, message
):
    provider, _ = _proposal_provider(monkeypatch, proposal)

    with pytest.raises(RuntimeError, match=message):
        provider.suggest_data_model("Create a model.")


def test_suggest_data_model_wraps_transport_failure(monkeypatch):
    provider, calls = _proposal_provider(
        monkeypatch,
        {},
        transport_error=OSError("connection refused"),
    )

    with pytest.raises(RuntimeError, match="could not reach"):
        provider.suggest_data_model("Create a model.")
    assert len(calls) == 1
