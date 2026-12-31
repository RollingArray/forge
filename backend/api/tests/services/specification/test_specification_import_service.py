import pytest

from app.services.specification.imports.service import (
    SpecificationImportService,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("12.3400", "12.3400"),
        ("0.123456789123456789", "0.123456789123456789"),
        ("-999999999999999999.123456789", "-999999999999999999.123456789"),
        ("  1.2500  ", "1.2500"),
        ("10", "10"),
    ],
)
def test_optional_decimal_text_preserves_exact_representation(
    value,
    expected,
):
    assert (
        SpecificationImportService._optional_decimal_text(value)
        == expected
    )


@pytest.mark.parametrize(
    "value",
    ["NaN", "Infinity", "-Infinity", "not-a-number"],
)
def test_optional_decimal_text_rejects_invalid_or_non_finite_values(value):
    with pytest.raises(ValueError):
        SpecificationImportService._optional_decimal_text(value)


def test_optional_decimal_text_returns_none_for_blank_input():
    assert SpecificationImportService._optional_decimal_text("") is None
    assert SpecificationImportService._optional_decimal_text("   ") is None


def test_import_converts_categorical_weights():
    service = SpecificationImportService()

    generation = service._convert_generation(
        field_type="CATEGORICAL",
        values={
            "generation_strategy": "RANDOM",
            "distribution": "CATEGORICAL",
            "values": '["PLANNED", "RELEASED", "COMPLETED"]',
            "weights": "[60, 25, 15]",
        },
    )

    assert generation["parameters"]["values"] == [
        "PLANNED", "RELEASED", "COMPLETED"
    ]
    assert generation["parameters"]["weights"] == [60, 25, 15]


@pytest.mark.parametrize(
    "weights",
    [
        "[60, 40]",
        "[60, -40, 80]",
        "[0, 0, 0]",
        "[60, NaN, 40]",
        "[true, 40, 60]",
        "not-json",
    ],
)
def test_import_rejects_invalid_categorical_weights(weights):
    service = SpecificationImportService()

    with pytest.raises(ValueError):
        service._convert_generation(
            field_type="CATEGORICAL",
            values={
                "generation_strategy": "RANDOM",
                "distribution": "CATEGORICAL",
                "values": '["A", "B", "C"]',
                "weights": weights,
            },
        )


def test_import_rejects_unknown_identity_strategy():
    service = SpecificationImportService()
    issues = []
    parsed = {
        "rows": [{
            "row_number": 2,
            "values": {
                "entity": "CUSTOMER",
                "field": "CUSTOMER_ID",
                "type": "IDENTIFIER",
                "identity_strategy": "RANDOM",
                "identity_start": "",
            },
        }],
    }

    converted = service._convert_fields(parsed, issues)

    assert converted == []
    assert issues == [{
        "section": "fields_and_keys",
        "row": 2,
        "column": "identity_strategy",
        "message": "Must be UUID or SEQUENTIAL_ID.",
    }]
