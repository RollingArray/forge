"""
Specification Import Constants

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the canonical vocabulary and CSV schemas used during import.

Responsibilities:
-----------------
- Expose section and required CSV headers.
- Provide supported specification vocabulary sets.
- Keep import validation aligned with domain enums.
"""

from __future__ import annotations

from typing import get_args

from app.constants.specification_vocabulary import (
    ConstraintOperator,
    DISTRIBUTION_VALUES,
    FieldType,
    GENERATION_STRATEGY_VALUES,
    IDENTITY_STRATEGY_VALUES,
    RelationshipParticipation,
    RelationshipType,
    SEMANTIC_MODES as CANONICAL_SEMANTIC_MODES,
    STRING_CHARACTER_SET_VALUES,
    STRING_GENERATOR_VALUES,
)
from app.models.population_scaling_model import POPULATION_SCALING_VALUES


class SpecificationImportConstants:
    SECTION_HEADERS: dict[str, tuple[str, ...]] = {
        "entities": (
            "entity",
            "description",
            "population_count",
            "population_scaling",
        ),
        "fields_and_keys": (
            "entity",
            "field",
            "type",
            "identity_position",
            "identity_strategy",
            "identity_start",
            "generation_strategy",
            "distribution",
            "generator",
            "minimum",
            "maximum",
            "minimum_length",
            "maximum_length",
            "character_set",
            "pattern",
            "semantic_description",
            "semantic_mode",
            "values",
            "weights",
        ),
        "foreign_keys": (
            "source_entity",
            "source_fields",
            "target_entity",
        ),
        "relationships": (
            "source_entity",
            "target_entity",
            "type",
            "source_participation",
            "target_participation",
        ),
        "constraints": (
            "entity",
            "field",
            "operator",
            "value",
        ),
    }

    REQUIRED_HEADERS: dict[str, tuple[str, ...]] = {
        "entities": ("entity",),
        "fields_and_keys": ("entity", "field", "type"),
        "foreign_keys": (
            "source_entity",
            "source_fields",
            "target_entity",
        ),
        "relationships": (
            "source_entity",
            "target_entity",
            "type",
        ),
        "constraints": ("entity", "field", "operator", "value"),
    }

    FIELD_TYPES = set(get_args(FieldType))

    IDENTITY_STRATEGIES = set(IDENTITY_STRATEGY_VALUES)

    GENERATION_STRATEGIES = set(GENERATION_STRATEGY_VALUES)

    DISTRIBUTIONS = set(DISTRIBUTION_VALUES)

    STRING_GENERATORS = set(STRING_GENERATOR_VALUES)

    CHARACTER_SETS = set(STRING_CHARACTER_SET_VALUES)

    SEMANTIC_MODES = set(CANONICAL_SEMANTIC_MODES)

    RELATIONSHIP_TYPES = set(get_args(RelationshipType))

    PARTICIPATION_TYPES = set(get_args(RelationshipParticipation))

    CONSTRAINT_OPERATORS = set(get_args(ConstraintOperator))

    POPULATION_SCALING = set(POPULATION_SCALING_VALUES)
