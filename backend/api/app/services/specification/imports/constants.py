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
    Distribution,
    FieldType,
    GenerationStrategy,
    IdentityStrategy,
    RelationshipParticipation,
    RelationshipType,
    SemanticMode,
    StringCharacterSet,
    StringGenerator,
)
from app.models.specification_entity_model import PopulationScaling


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

    IDENTITY_STRATEGIES = set(get_args(IdentityStrategy))

    GENERATION_STRATEGIES = set(get_args(GenerationStrategy))

    DISTRIBUTIONS = set(get_args(Distribution))

    STRING_GENERATORS = set(get_args(StringGenerator))

    CHARACTER_SETS = set(get_args(StringCharacterSet))

    SEMANTIC_MODES = set(get_args(SemanticMode))

    RELATIONSHIP_TYPES = set(get_args(RelationshipType))

    PARTICIPATION_TYPES = set(get_args(RelationshipParticipation))

    CONSTRAINT_OPERATORS = set(get_args(ConstraintOperator))

    POPULATION_SCALING = {item.value for item in PopulationScaling}
