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

from typing import Literal


FieldType = Literal[
    "IDENTIFIER",
    "STRING",
    "INTEGER",
    "DECIMAL",
    "BOOLEAN",
    "CATEGORICAL",
]

IdentityStrategy = Literal[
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

SemanticMode = Literal[
    "UNIQUE",
    "VOCABULARY",
]

RelationshipType = Literal[
    "ONE_TO_ONE",
    "ONE_TO_MANY",
    "MANY_TO_ONE",
    "MANY_TO_MANY",
]

RelationshipParticipation = Literal[
    "MANDATORY",
    "OPTIONAL",
]

ConstraintOperator = Literal[
    ">",
    ">=",
    "<",
    "<=",
    "==",
    "!=",
]
