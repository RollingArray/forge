"""Tests for canonical field-type vocabulary.

Author:
-------
Ranjoy Sen
"""

from app.constants import specification_vocabulary as vocabulary


def test_field_type_constants_preserve_canonical_values():
    assert vocabulary.FIELD_TYPE_IDENTIFIER == "IDENTIFIER"
    assert vocabulary.FIELD_TYPE_STRING == "STRING"
    assert vocabulary.FIELD_TYPE_INTEGER == "INTEGER"
    assert vocabulary.FIELD_TYPE_DECIMAL == "DECIMAL"
    assert vocabulary.FIELD_TYPE_BOOLEAN == "BOOLEAN"
    assert vocabulary.FIELD_TYPE_CATEGORICAL == "CATEGORICAL"


def test_field_type_values_remain_compatible():
    assert vocabulary.FIELD_TYPE_VALUES == (
        "IDENTIFIER",
        "STRING",
        "INTEGER",
        "DECIMAL",
        "BOOLEAN",
        "CATEGORICAL",
    )
    assert vocabulary.FIELD_TYPES == frozenset(
        vocabulary.FIELD_TYPE_VALUES
    )


def test_numeric_field_types_use_canonical_constants():
    assert vocabulary.NUMERIC_FIELD_TYPES == frozenset({
        vocabulary.FIELD_TYPE_INTEGER,
        vocabulary.FIELD_TYPE_DECIMAL,
    })


def test_categorical_field_type_and_distribution_are_distinct():
    assert vocabulary.FIELD_TYPE_CATEGORICAL == "CATEGORICAL"
    assert vocabulary.DISTRIBUTION_CATEGORICAL == "CATEGORICAL"


def test_constraint_operator_mapping_preserves_exact_contract():
    assert dict(vocabulary.CONSTRAINT_OPERATORS_BY_FIELD_TYPE) == {
        vocabulary.FIELD_TYPE_INTEGER: frozenset({">", ">=", "<", "<="}),
        vocabulary.FIELD_TYPE_DECIMAL: frozenset({">", ">=", "<", "<="}),
        vocabulary.FIELD_TYPE_STRING: frozenset({"==", "!="}),
        vocabulary.FIELD_TYPE_CATEGORICAL: frozenset({"==", "!="}),
    }
