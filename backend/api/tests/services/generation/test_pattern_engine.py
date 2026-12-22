import random

import pytest

from app.services.generation.engine.pattern_engine import (
    PatternEngine,
    PatternSyntaxError,
)


@pytest.mark.parametrize(
    ("pattern", "expected"),
    [
        ("SUP-####", "SUP-"),
        ("SUP-#{6}", "SUP-"),
        ("{A..Z}{3}", ""),
        ("(IN|US|UK)", ""),
        ("PRD-{0001..9999}", "PRD-"),
    ],
)
def test_pattern_generates_expected_structure(pattern, expected):
    value = PatternEngine.generate(pattern, random.Random(42))
    assert value.startswith(expected)


def test_legacy_tokens_generate_supported_characters():
    value = PatternEngine.generate("#AaX", random.Random(42))
    assert value[0].isdigit()
    assert value[1].isupper()
    assert value[2].islower()
    assert value[3].isalnum()


def test_numeric_range_preserves_fixed_width():
    value = PatternEngine.generate("{000001..999999}", random.Random(42))
    assert len(value) == 6
    assert value.isdigit()


def test_character_range_generates_requested_count():
    value = PatternEngine.generate("{A..Z}{3}", random.Random(42))
    assert len(value) == 3
    assert value.isupper()


def test_alternatives_generate_only_configured_values():
    allowed = {"IN", "US", "UK"}
    for seed in range(100):
        assert PatternEngine.generate(
            "(IN|US|UK)", random.Random(seed)
        ) in allowed


def test_variable_repetition_respects_bounds():
    for seed in range(100):
        value = PatternEngine.generate(
            "#{2,6}", random.Random(seed)
        )
        assert 2 <= len(value) <= 6
        assert value.isdigit()


@pytest.mark.parametrize(
    "pattern",
    [
        "",
        "(IN|US",
        "IN|US",
        "{9..1}",
        "{Z..A}",
        "{A..z}",
        "#{0}",
        "#{5,2}",
        "#{257}",
        "#{abc}",
        "ABC\\",
        "{invalid}",
    ],
)
def test_malformed_patterns_are_rejected(pattern):
    with pytest.raises(PatternSyntaxError):
        PatternEngine.generate(pattern, random.Random(42))



def test_numeric_range_can_follow_escaped_literal_text():
    allowed = {"A1", "A2", "A3"}

    for seed in range(100):
        value = PatternEngine.generate(r"\A{1..3}", random.Random(seed))
        assert value in allowed



def test_output_at_maximum_length_is_allowed():
    pattern = "#{256}" * 16
    value = PatternEngine.generate(pattern, random.Random(42))

    assert len(value) == 4096


def test_output_exceeding_maximum_length_is_rejected():
    pattern = "#{256}" * 17

    with pytest.raises(PatternSyntaxError, match="exceeds 4096"):
        PatternEngine.generate(pattern, random.Random(42))


def test_validation_returns_errors_instead_of_raising():
    assert PatternEngine.validate("{9..1}")


def test_escaped_legacy_token_is_literal():
    assert PatternEngine.generate(r"\#", random.Random(42)) == "#"


def test_range_can_follow_a_legacy_token():
    for seed in range(100):
        value = PatternEngine.generate("A{1..3}", random.Random(seed))

        assert len(value) == 2
        assert value[0].isupper()
        assert value[1] in "123"


def test_nested_alternatives_generate_only_configured_values():
    allowed = {"IN", "US", "UK"}

    for seed in range(100):
        value = PatternEngine.generate(
            "(IN|(US|UK))",
            random.Random(seed),
        )

        assert value in allowed


def test_escaped_structural_delimiters_are_literals():
    value = PatternEngine.generate(
        r"\(\{\}\)\|",
        random.Random(42),
    )

    assert value == "({})|"

def test_escaped_token_inside_alternative_remains_literal():
    allowed = {"ENG", "MFG", "QA"}

    for seed in range(100):
        value = PatternEngine.generate(
            r"(ENG|MFG|Q\A)",
            random.Random(seed),
        )
        assert value in allowed


def test_alternatives_can_mix_literal_and_generated_branches():
    import string

    generated_values = []

    for seed in range(100):
        value = PatternEngine.generate(
            r"(Q\A|QX)",
            random.Random(seed),
        )

        assert len(value) == 2
        assert value.startswith("Q")
        assert value[1] in string.ascii_letters + string.digits

        generated_values.append(value)

    assert "QA" in generated_values
    assert any(value[1].islower() for value in generated_values)


def test_escaped_tokens_remain_literal_in_sequences():
    value = PatternEngine.generate(
        r"P\ART-\A\A",
        random.Random(42),
    )
    assert value == "PART-AA"


def test_enterprise_work_order_preserves_department_alternatives():
    departments = {"ENG", "MFG", "QA"}

    for seed in range(100):
        value = PatternEngine.generate(
            r"WO-(ENG|MFG|Q\A)-{2026..2030}-#{6}",
            random.Random(seed),
        )

        prefix, department, year, sequence = value.split("-")

        assert prefix == "WO"
        assert department in departments
        assert 2026 <= int(year) <= 2030
        assert len(sequence) == 6
        assert sequence.isdigit()


# Representative Aerospace catalogue coverage.
# Date-shaped expressions are checked for string structure only. They are
# deliberately not treated as calendar-aware date validation.
@pytest.mark.parametrize(
    ("pattern", "expected_regex"),
    [
        ("CUS-####", r"CUS-\d{4}"),
        (r"(IN|US|UK|Q\A)-####", r"(?:IN|US|UK|QA)-\d{4}"),
        (r"REF-\#-####", r"REF-#-\d{4}"),
        ("{2021..2025}/{01..12}/{01..31}",
         r"202[1-5]/(?:0[1-9]|1[0-2])/(?:0[1-9]|[12][0-9]|3[01])"),
        ("{2026..2030}/{01..12}/{01..31}",
         r"20(?:2[6-9]|30)/(?:0[1-9]|1[0-2])/(?:0[1-9]|[12][0-9]|3[01])"),
        ("########", r"\d{8}"),
        ("BU-AA", r"BU-[A-Z]{2}"),
        ("PL-aa", r"PL-[a-z]{2}"),
        ("{A..Z}{A..Z}", r"[A-Z]{2}"),
        ("{a..z}{a..z}", r"[a-z]{2}"),
        ("PRD-XXX-###", r"PRD-[A-Za-z0-9]{3}-\d{3}"),
        ("PRD-{A..Z}-#{4}", r"PRD-[A-Z]-\d{4}"),
        ("REV-AA##", r"REV-[A-Z]{2}\d{2}"),
        ("LOT-#{6}", r"LOT-\d{6}"),
        (r"(\AB|CD){2}", r"(?:AB|CD){2}"),
        ("APP-AAA-####", r"[A-Z]PP-[A-Z]{3}-\d{4}"),
        ("PN-AAAA-####", r"PN-[A-Z]{4}-\d{4}"),
        (r"B\ATCH-#{2,6}", r"BATCH-\d{2,6}"),
        ("BOM-####-aa", r"BOM-\d{4}-[a-z]{2}"),
        ("BOM-{0001..9999}", r"BOM-\d{4}"),
        ("SUP-XXX###", r"SUP-[A-Za-z0-9]{3}\d{3}"),
        ("SUP-{A..Z}{A..Z}-####", r"SUP-[A-Z]{2}-\d{4}"),
        ("SPN-AA-####", r"SPN-[A-Z]{2}-\d{4}"),
        ("PO-####-XXXX", r"PO-\d{4}-[A-Za-z0-9]{4}"),
        ("##/##/####", r"\d{2}/\d{2}/\d{4}"),
        ("WO-AAA-####", r"WO-[A-Z]{3}-\d{4}"),
        ("OP-aa-XX##", r"OP-[a-z]{2}-[A-Za-z0-9]{2}\d{2}"),
        ("##:##:##", r"\d{2}:\d{2}:\d{2}"),
        ("BATCH-#{2,6}", r"B[A-Z]TCH-\d{2,6}"),
    ],
)
def test_aerospace_catalogue_patterns_generate_conforming_values(
    pattern,
    expected_regex,
):
    import re

    assert PatternEngine.validate(pattern) == []

    for seed in range(50):
        value = PatternEngine.generate(pattern, random.Random(seed))
        assert re.fullmatch(expected_regex, value), (
            f"Pattern {pattern!r} generated non-conforming value "
            f"{value!r} with seed {seed}"
        )


def test_repeated_alternative_group_generates_only_configured_branches():
    import re

    pattern = r"(\AB|CD){2}"
    expected = re.compile(r"(?:AB|CD){2}")

    for seed in range(100):
        value = PatternEngine.generate(pattern, random.Random(seed))
        assert expected.fullmatch(value), (
            f"Unexpected repeated-group value: {value!r}"
        )


def test_pattern_compilation_is_cached():
    import app.services.generation.engine.pattern_engine as pattern_engine

    pattern_engine._compile_pattern.cache_clear()

    pattern = "{01..05}.{01..05}.2027"

    first = pattern_engine._compile_pattern(pattern)
    second = pattern_engine._compile_pattern(pattern)

    assert first is second

    stats = pattern_engine._compile_pattern.cache_info()
    assert stats.misses == 1
    assert stats.hits == 1
    assert stats.maxsize == 512


def test_validation_and_generation_share_compiled_pattern():
    import app.services.generation.engine.pattern_engine as pattern_engine

    pattern_engine._compile_pattern.cache_clear()

    pattern = "SUP-#{6}"

    assert pattern_engine.PatternEngine.validate(pattern) == []

    after_validation = pattern_engine._compile_pattern.cache_info()
    assert after_validation.misses == 1

    value = pattern_engine.PatternEngine.generate(
        pattern,
        random.Random(42),
    )

    after_generation = pattern_engine._compile_pattern.cache_info()

    assert value.startswith("SUP-")
    assert after_generation.misses == 1
    assert after_generation.hits >= 1
