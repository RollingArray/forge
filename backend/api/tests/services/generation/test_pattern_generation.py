import pytest

from app.services.generation.engine.generator import GenerationError, Generator


def pattern_field(pattern):
    return {
        "name": "SUPPLIER_CODE",
        "type": "STRING",
        "generation": {
            "strategy": "RANDOM",
            "generator": "PATTERN",
            "parameters": {"pattern": pattern},
        },
    }


def test_generator_produces_fixed_length_numeric_pattern():
    value = Generator(seed=42).generate_value(
        field=pattern_field("SUP-#{6}"),
        row_number=1,
    )

    assert value.startswith("SUP-")
    assert len(value) == 10
    assert value[4:].isdigit()


def test_generator_produces_configured_alternatives():
    allowed = {"IN", "US", "UK"}
    generator = Generator(seed=42)

    values = {
        generator.generate_value(
            field=pattern_field("(IN|US|UK)"),
            row_number=index,
        )
        for index in range(100)
    }

    assert values <= allowed
    assert values


def test_generator_is_reproducible_for_identical_seeds():
    field = pattern_field("CTR-(IN|US|UK)-{000001..999999}")

    first = Generator(seed=42)
    second = Generator(seed=42)

    first_values = [
        first.generate_value(field=field, row_number=index)
        for index in range(20)
    ]
    second_values = [
        second.generate_value(field=field, row_number=index)
        for index in range(20)
    ]

    assert first_values == second_values


def test_generator_preserves_legacy_pattern_tokens():
    value = Generator(seed=42).generate_value(
        field=pattern_field("#AaX"),
        row_number=1,
    )

    assert value[0].isdigit()
    assert value[1].isupper()
    assert value[2].islower()
    assert value[3].isalnum()


def test_generator_rejects_invalid_pattern():
    with pytest.raises(GenerationError, match="Invalid pattern"):
        Generator(seed=42).generate_value(
            field=pattern_field("#{abc}"),
            row_number=1,
        )


def test_generator_preserves_leading_and_trailing_pattern_whitespace():
    pattern = "  BCD  "

    value = Generator(seed=42).generate_value(
        field=pattern_field(pattern),
        row_number=1,
    )

    assert value == pattern

