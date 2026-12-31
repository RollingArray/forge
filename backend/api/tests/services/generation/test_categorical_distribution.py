"""Tests for weighted categorical generation."""

import random

import pytest

from app.services.generation.engine.generator import GenerationError, Generator


def categorical_field(values, weights=None, include_weights=True):
    parameters = {"values": values}
    if include_weights:
        parameters["weights"] = weights

    return {
        "name": "CATEGORY",
        "type": "CATEGORICAL",
        "generation": {
            "strategy": "RANDOM",
            "distribution": "CATEGORICAL",
            "parameters": parameters,
        },
    }


def generate_sequence(seed, field, count):
    generator = Generator(seed=seed)
    return [
        generator.generate_value(field=field, row_number=index)
        for index in range(count)
    ]


def test_unweighted_categorical_generation_preserves_legacy_random_choice():
    values = ["A", "B", "C"]
    field = categorical_field(values, include_weights=False)

    expected_random = random.Random(42)
    expected = [expected_random.choice(values) for _ in range(100)]

    assert generate_sequence(42, field, 100) == expected


def test_weighted_categorical_generation_is_reproducible():
    field = categorical_field(["A", "B"], [80, 20])

    first = generate_sequence(42, field, 1000)
    second = generate_sequence(42, field, 1000)

    assert first == second


def test_weighted_categorical_generation_approximates_configured_distribution():
    field = categorical_field(["A", "B"], [80, 20])
    values = generate_sequence(42, field, 20000)

    proportion_a = values.count("A") / len(values)

    assert proportion_a == pytest.approx(0.8, abs=0.02)


def test_zero_weight_category_is_never_selected():
    field = categorical_field(["A", "B"], [1, 0])

    values = generate_sequence(42, field, 1000)

    assert set(values) == {"A"}


@pytest.mark.parametrize(
    "weights",
    [
        None,
        [],
        [1],
        [1, -1],
        [0, 0],
        [1, float("inf")],
        [1, float("nan")],
        [True, 1],
        ["invalid", 1],
    ],
)
def test_generator_rejects_invalid_weights(weights):
    field = categorical_field(["A", "B"], weights)

    with pytest.raises(GenerationError):
        generate_sequence(42, field, 1)
