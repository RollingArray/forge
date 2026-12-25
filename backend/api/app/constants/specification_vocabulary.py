"""
File: specification_vocabulary.py
Title: Specification Vocabulary

Author:
-------
Ranjoy Sen

Purpose:
--------
Define canonical literal types accepted by FORGE specifications.

Responsibilities:
-----------------
- Define supported field and identity types.
- Define generation strategies and distributions.
- Define semantic generation and character-set values.
- Define relationship and participation types.
- Define supported constraint operators.
"""

from types import MappingProxyType
from typing import Literal, get_args


FieldType = Literal[
    "IDENTIFIER",
    "STRING",
    "INTEGER",
    "DECIMAL",
    "BOOLEAN",
    "CATEGORICAL",
]
FIELD_TYPE_IDENTIFIER = "IDENTIFIER"
FIELD_TYPE_STRING = "STRING"
FIELD_TYPE_INTEGER = "INTEGER"
FIELD_TYPE_DECIMAL = "DECIMAL"
FIELD_TYPE_BOOLEAN = "BOOLEAN"
FIELD_TYPE_CATEGORICAL = "CATEGORICAL"

FIELD_TYPE_VALUES = get_args(FieldType)
FIELD_TYPES = frozenset(FIELD_TYPE_VALUES)
NUMERIC_FIELD_TYPES = frozenset({FIELD_TYPE_INTEGER, FIELD_TYPE_DECIMAL})

IdentityStrategy = Literal[
    "UUID",
    "SEQUENTIAL_ID",
]
IDENTITY_STRATEGY_UUID = "UUID"
IDENTITY_STRATEGY_SEQUENTIAL_ID = "SEQUENTIAL_ID"
IDENTITY_STRATEGY_VALUES = get_args(IdentityStrategy)
IDENTITY_STRATEGIES = frozenset(IDENTITY_STRATEGY_VALUES)

GenerationStrategy = Literal[
    "RANDOM",
]

GENERATION_STRATEGY_RANDOM = "RANDOM"
GENERATION_STRATEGY_VALUES = get_args(GenerationStrategy)
GENERATION_STRATEGIES = frozenset(GENERATION_STRATEGY_VALUES)

Distribution = Literal[
    "UNIFORM",
    "CATEGORICAL",
    "DISCRETE_UNIFORM",
    "NORMAL",
    "POISSON",
]
DISTRIBUTION_UNIFORM = "UNIFORM"
DISTRIBUTION_CATEGORICAL = "CATEGORICAL"
DISTRIBUTION_DISCRETE_UNIFORM = "DISCRETE_UNIFORM"
DISTRIBUTION_NORMAL = "NORMAL"
DISTRIBUTION_POISSON = "POISSON"

DISTRIBUTION_VALUES = get_args(Distribution)
DISTRIBUTIONS = frozenset(DISTRIBUTION_VALUES)

INTEGER_DISTRIBUTIONS = frozenset({
    DISTRIBUTION_UNIFORM,
    DISTRIBUTION_DISCRETE_UNIFORM,
})

DECIMAL_DISTRIBUTIONS = frozenset({
    DISTRIBUTION_UNIFORM,
    DISTRIBUTION_NORMAL,
})

StringGenerator = Literal[
    "RANDOM_STRING",
    "PATTERN",
    "SEMANTIC",
]

STRING_GENERATOR_RANDOM_STRING = "RANDOM_STRING"
STRING_GENERATOR_PATTERN = "PATTERN"
STRING_GENERATOR_SEMANTIC = "SEMANTIC"

STRING_GENERATOR_VALUES = get_args(StringGenerator)
STRING_GENERATORS = frozenset(STRING_GENERATOR_VALUES)

StringCharacterSet = Literal[
    "ALPHA",
    "DIGITS",
    "ALPHANUMERIC",
]

STRING_CHARACTER_SET_ALPHA = "ALPHA"
STRING_CHARACTER_SET_DIGITS = "DIGITS"
STRING_CHARACTER_SET_ALPHANUMERIC = "ALPHANUMERIC"

STRING_CHARACTER_SET_VALUES = get_args(StringCharacterSet)
STRING_CHARACTER_SETS = frozenset(STRING_CHARACTER_SET_VALUES)

SemanticMode = Literal[
    "UNIQUE",
    "VOCABULARY",
]

SEMANTIC_MODE_UNIQUE = "UNIQUE"
SEMANTIC_MODE_VOCABULARY = "VOCABULARY"

SEMANTIC_MODE_VALUES = get_args(SemanticMode)
SEMANTIC_MODES = frozenset(SEMANTIC_MODE_VALUES)

RelationshipType = Literal[
    "ONE_TO_ONE",
    "ONE_TO_MANY",
    "MANY_TO_ONE",
    "MANY_TO_MANY",
]

RELATIONSHIP_TYPE_ONE_TO_ONE = "ONE_TO_ONE"
RELATIONSHIP_TYPE_ONE_TO_MANY = "ONE_TO_MANY"
RELATIONSHIP_TYPE_MANY_TO_ONE = "MANY_TO_ONE"
RELATIONSHIP_TYPE_MANY_TO_MANY = "MANY_TO_MANY"

RelationshipParticipation = Literal[
    "MANDATORY",
    "OPTIONAL",
]

RELATIONSHIP_PARTICIPATION_MANDATORY = "MANDATORY"
RELATIONSHIP_PARTICIPATION_OPTIONAL = "OPTIONAL"

RELATIONSHIP_TYPE_VALUES = get_args(RelationshipType)
RELATIONSHIP_TYPES = frozenset(RELATIONSHIP_TYPE_VALUES)

MAPPED_RELATIONSHIP_TYPES = frozenset({
    RELATIONSHIP_TYPE_ONE_TO_ONE,
    RELATIONSHIP_TYPE_ONE_TO_MANY,
    RELATIONSHIP_TYPE_MANY_TO_ONE,
})

RELATIONSHIP_PARTICIPATION_VALUES = get_args(
    RelationshipParticipation
)

ConstraintOperator = Literal[
    ">",
    ">=",
    "<",
    "<=",
    "==",
    "!=",
]


CONSTRAINT_OPERATORS_BY_FIELD_TYPE = MappingProxyType({
    FIELD_TYPE_INTEGER: frozenset({">", ">=", "<", "<="}),
    FIELD_TYPE_DECIMAL: frozenset({">", ">=", "<", "<="}),
    FIELD_TYPE_STRING: frozenset({"==", "!="}),
    FIELD_TYPE_CATEGORICAL: frozenset({"==", "!="}),
})
