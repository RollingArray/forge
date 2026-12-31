"""
Scalar Generator

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides the public deterministic scalar-generation interface for FORGE.
Dispatches field definitions to the appropriate generation strategy.

Responsibilities:
-----------------
- Dispatch supported field types to their generation implementations.
- Generate identifiers, strings, categorical and Boolean values.
- Delegate numeric generation while preserving shared random state.
- Expose the common GenerationError exception for compatibility.
"""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes

import random
from decimal import Decimal, InvalidOperation
from typing import Any

from app.services.generation.engine.generation_error import GenerationError
from app.services.generation.engine.numeric_generator import NumericGenerator
from app.services.generation.engine.pattern_engine import (
    PatternEngine,
    PatternSyntaxError,
)




class Generator:
    """Generate scalar values from production FORGE field definitions."""

    def __init__(self, seed: int) -> None:
        self._random = random.Random(seed)
        self._numeric = NumericGenerator(self._random)

    def choose_from(
        self,
        values: list[str],
    ) -> str:
        """Choose one value deterministically from a semantic vocabulary."""

        if not values:
            raise GenerationError(
                "Cannot choose from an empty value list."
            )

        return str(self._random.choice(values))

    def generate_value(
        self,
        field: dict[str, Any],
        row_number: int,
    ) -> Any:
        """Generate one scalar value from a field definition."""

        field_type = field.get("type")

        if field_type == specification_codes.FIELD_TYPE_IDENTIFIER:
            return self._generate_identifier(
                field=field,
                row_number=row_number,
            )

        if field_type == specification_codes.FIELD_TYPE_STRING:
            return self._generate_string(
                field=field,
            )

        if field_type == specification_codes.FIELD_TYPE_CATEGORICAL:
            return self._generate_categorical(
                field=field,
            )

        if field_type == specification_codes.FIELD_TYPE_INTEGER:
            return self._generate_integer(
                field=field,
            )

        if field_type == specification_codes.FIELD_TYPE_DECIMAL:
            return self._generate_decimal(
                field=field,
            )

        if field_type == specification_codes.FIELD_TYPE_BOOLEAN:
            return self._generate_boolean()

        raise GenerationError(
            f"Unsupported field type: {field_type!r}"
        )

    @staticmethod
    def _generate_identifier(
        *,
        field: dict[str, Any],
        row_number: int,
    ) -> int:
        """Generate an identifier according to its identity strategy."""

        identity = field.get("identity") or {}
        strategy = identity.get("strategy")

        if strategy != specification_codes.IDENTITY_STRATEGY_SEQUENTIAL_ID:
            raise GenerationError(
                "Unsupported identifier strategy: "
                f"{strategy!r}"
            )

        start = identity.get("start", 1)
        if isinstance(start, bool) or not isinstance(start, int) or start < 1:
            raise GenerationError(
                "Sequential identifier start must be a positive integer."
            )

        return start + row_number - 1

    def _generate_string(
        self,
        *,
        field: dict[str, Any],
    ) -> str:
        """Generate a string according to its declared generator."""

        generation = field.get("generation") or {}
        parameters = generation.get("parameters") or {}
        generator = generation.get("generator")
        field_name = field.get("name", "FIELD")

        if generator == specification_codes.STRING_GENERATOR_RANDOM_STRING:
            minimum = parameters.get("minimum_length")
            maximum = parameters.get("maximum_length")
            character_set = parameters.get("character_set")


            if (
                isinstance(minimum, bool)
                or not isinstance(minimum, int)
                or isinstance(maximum, bool)
                or not isinstance(maximum, int)
                or minimum < 1
                or maximum < minimum
            ):
                raise GenerationError(
                    f"Invalid string length range for {field_name}."
                )

            alphabets = {
                specification_codes.STRING_CHARACTER_SET_ALPHA:
                    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
                specification_codes.STRING_CHARACTER_SET_DIGITS:
                    "0123456789",
                specification_codes.STRING_CHARACTER_SET_ALPHANUMERIC: (
                    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                    "abcdefghijklmnopqrstuvwxyz"
                    "0123456789"
                ),
            }
            alphabet = alphabets.get(character_set)

            if alphabet is None:
                raise GenerationError(
                    f"Unsupported character set for {field_name}: "
                    f"{character_set!r}"
                )

            length = self._random.randint(minimum, maximum)
            return "".join(
                self._random.choice(alphabet)
                for _ in range(length)
            )

        if generator == specification_codes.STRING_GENERATOR_PATTERN:
            pattern = parameters.get("pattern")

            if not isinstance(pattern, str) or not pattern.strip():
                raise GenerationError(
                    f"Pattern string field requires a non-empty pattern: "
                    f"{field_name}"
                )

            try:
                return PatternEngine.generate(
                    pattern=pattern,
                    random_source=self._random,
                )
            except PatternSyntaxError as exc:
                raise GenerationError(
                    f"Invalid pattern for {field_name}: {exc}"
                ) from exc

        if generator == specification_codes.STRING_GENERATOR_SEMANTIC:
            raise GenerationError(
                f"Semantic generation for {field_name} must be handled "
                "by RowGenerator."
            )

        raise GenerationError(
            f"Unsupported string generator for {field_name}: "
            f"{generator!r}"
        )

    def _generate_categorical(
        self,
        *,
        field: dict[str, Any],
    ) -> str:
        """Generate a deterministic categorical value."""

        generation = field.get("generation") or {}
        parameters = generation.get("parameters") or {}
        values = parameters.get("values")

        if not isinstance(values, list) or not values:
            raise GenerationError(
                "Categorical field requires a non-empty values list: "
                f"{field.get('name')}"
            )

        if "weights" not in parameters:
            # Preserve the legacy random sequence for existing specifications.
            return str(self._random.choice(values))

        weights = parameters["weights"]

        if not isinstance(weights, list) or len(weights) != len(values):
            raise GenerationError(
                "Categorical weights must match the configured values list: "
                f"{field.get('name')}"
            )

        try:
            decimal_weights = [
                Decimal(str(weight))
                if not isinstance(weight, bool)
                else Decimal("-1")
                for weight in weights
            ]
        except (InvalidOperation, TypeError, ValueError):
            raise GenerationError(
                f"Invalid categorical weights for {field.get('name')}"
            ) from None

        if (
            any(not weight.is_finite() or weight < 0 for weight in decimal_weights)
            or not any(weight > 0 for weight in decimal_weights)
        ):
            raise GenerationError(
                f"Categorical weights must be finite, non-negative, "
                f"and have a positive total: {field.get('name')}"
            )

        maximum = max(decimal_weights)
        normalized_weights = [
            float(weight / maximum)
            for weight in decimal_weights
        ]

        return str(
            self._random.choices(
                values,
                weights=normalized_weights,
                k=1,
            )[0]
        )

    @staticmethod



    def _numeric_bounds(
        self,
        *,
        field: dict[str, Any],
        parameters: dict[str, Any],
        field_type: str,
    ) -> tuple[Decimal, Decimal]:
        """Delegate numeric bound validation."""

        return self._numeric._numeric_bounds(
            field=field,
            parameters=parameters,
            field_type=field_type,
        )

    def _generate_integer(self, *, field: dict[str, Any]) -> int:
        """Delegate integer generation."""

        return self._numeric._generate_integer(field=field)

    def _generate_decimal(self, *, field: dict[str, Any]) -> Decimal:
        """Delegate decimal generation."""

        return self._numeric._generate_decimal(field=field)


    def _generate_boolean(self) -> bool:
        """Generate a boolean value."""

        return bool(self._random.getrandbits(1))
