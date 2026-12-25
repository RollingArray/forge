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

FIELD_TYPE_VALUES = get_args(FieldType)
FIELD_TYPES = frozenset(FIELD_TYPE_VALUES)
NUMERIC_FIELD_TYPES = frozenset({"INTEGER", "DECIMAL"})

IdentityStrategy = Literal[
    "UUID",
    "SEQUENTIAL_ID",
]

GenerationStrategy = Literal[
    "RANDOM",
]

Distribution = Literal[
    "UNIFORM",
    "CATEGORICAL",
    "DISCRETE_UNIFORM",
    "NORMAL",
    "POISSON",
]

DISTRIBUTION_VALUES = get_args(Distribution)
DISTRIBUTIONS = frozenset(DISTRIBUTION_VALUES)

INTEGER_DISTRIBUTIONS = frozenset({
    "UNIFORM",
    "DISCRETE_UNIFORM",
})

DECIMAL_DISTRIBUTIONS = frozenset({
    "UNIFORM",
    "NORMAL",
})

StringGenerator = Literal[
    "RANDOM_STRING",
    "PATTERN",
    "SEMANTIC",
]

StringCharacterSet = Literal[
    "ALPHA",
    "DIGITS",
    "ALPHANUMERIC",
]

STRING_CHARACTER_SET_VALUES = get_args(StringCharacterSet)
STRING_CHARACTER_SETS = frozenset(STRING_CHARACTER_SET_VALUES)

SemanticMode = Literal[
    "UNIQUE",
    "VOCABULARY",
]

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
    "INTEGER": frozenset({">", ">=", "<", "<="}),
    "DECIMAL": frozenset({">", ">=", "<", "<="}),
    "STRING": frozenset({"==", "!="}),
    "CATEGORICAL": frozenset({"==", "!="}),
})
