"""
ImportGenerationConversion

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides reusable specification import implementation methods.

Responsibilities:
-----------------
- Implement the assigned specification import operations.
- Reuse shared validation and conversion behavior.
- Preserve existing method signatures and return structures.
"""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes
from typing import Any

from app.services.shared.validation.categorical_weights import (
    validate_categorical_weights,
)

from app.constants.specification_vocabulary import (
    DECIMAL_DISTRIBUTIONS,
    FieldType,
    INTEGER_DISTRIBUTIONS,
    NUMERIC_FIELD_TYPES,
)


class ImportGenerationConversionMixin:
    def _convert_generation(
        self,
        field_type: FieldType,
        values: dict[str, str],
    ) -> dict[str, Any] | None:
        strategy = values.get("generation_strategy", "").strip().upper()
        distribution = values.get("distribution", "").strip().upper()
        generator = values.get("generator", "").strip().upper()

        if strategy and strategy not in self.GENERATION_STRATEGIES:
            raise ValueError("generation_strategy must be RANDOM.")
        if distribution and distribution not in self.DISTRIBUTIONS:
            raise ValueError(
                f"Unsupported distribution: {distribution!r}."
            )
        if generator and generator not in self.STRING_GENERATORS:
            raise ValueError(f"Unsupported string generator: {generator!r}.")

        parameters: dict[str, Any] = {}

        if field_type == specification_codes.FIELD_TYPE_IDENTIFIER:
            if any((strategy, distribution, generator)):
                raise ValueError(
                    "IDENTIFIER fields use identity_strategy, not generation settings."
                )
            return None

        if field_type == specification_codes.FIELD_TYPE_BOOLEAN:
            if distribution or generator:
                raise ValueError(
                    "BOOLEAN fields support generation_strategy only."
                )

        elif field_type == specification_codes.FIELD_TYPE_STRING:
            if distribution:
                raise ValueError("STRING fields do not use a distribution.")
            if generator == specification_codes.STRING_GENERATOR_RANDOM_STRING:
                minimum = self._optional_integer(
                    values.get("minimum_length", ""), minimum=1
                )
                maximum = self._optional_integer(
                    values.get("maximum_length", ""), minimum=1
                )
                charset = values.get("character_set", "").strip().upper()

                if minimum is not None:
                    parameters["minimum_length"] = minimum
                if maximum is not None:
                    parameters["maximum_length"] = maximum
                if charset:
                    if charset not in self.CHARACTER_SETS:
                        raise ValueError(
                            "character_set must be ALPHA, DIGITS, or ALPHANUMERIC."
                        )
                    parameters["character_set"] = charset

            elif generator == specification_codes.STRING_GENERATOR_PATTERN:
                pattern = values.get("pattern", "")
                if pattern.strip():
                    parameters["pattern"] = pattern

            elif generator == specification_codes.STRING_GENERATOR_SEMANTIC:
                description = values.get("semantic_description", "").strip()
                mode = values.get("semantic_mode", "").strip().upper()
                if description:
                    parameters["description"] = description
                if mode:
                    if mode not in self.SEMANTIC_MODES:
                        raise ValueError(
                            "semantic_mode must be UNIQUE or VOCABULARY."
                        )
                    parameters["mode"] = mode

            elif any(
                values.get(column, "").strip()
                for column in (
                    "minimum_length", "maximum_length", "character_set",
                    "pattern", "semantic_description", "semantic_mode",
                )
            ):
                raise ValueError(
                    "Specify a supported generator before supplying its parameters."
                )

        elif field_type in NUMERIC_FIELD_TYPES:
            if generator:
                raise ValueError(
                    f"{field_type} fields use distribution, not generator."
                )
            if field_type == specification_codes.FIELD_TYPE_INTEGER:
                minimum = self._optional_number(values.get("minimum", ""))
                maximum = self._optional_number(values.get("maximum", ""))
            else:
                minimum = self._optional_decimal_text(
                    values.get("minimum", "")
                )
                maximum = self._optional_decimal_text(
                    values.get("maximum", "")
                )

            if minimum is not None:
                parameters["minimum"] = minimum
            if maximum is not None:
                parameters["maximum"] = maximum

            if field_type == specification_codes.FIELD_TYPE_INTEGER:
                if distribution and distribution not in INTEGER_DISTRIBUTIONS:
                    raise ValueError(
                        "INTEGER supports UNIFORM or DISCRETE_UNIFORM."
                    )
                for key, value in (
                    ("minimum", minimum), ("maximum", maximum)
                ):
                    if value is not None and isinstance(value, float):
                        raise ValueError(
                            f"INTEGER {key} must be a whole number."
                        )
            elif distribution and distribution not in DECIMAL_DISTRIBUTIONS:
                raise ValueError("DECIMAL supports UNIFORM or NORMAL.")

        elif field_type == specification_codes.FIELD_TYPE_CATEGORICAL:
            if generator:
                raise ValueError(
                    "CATEGORICAL fields use distribution, not generator."
                )
            if distribution and distribution != specification_codes.DISTRIBUTION_CATEGORICAL:
                raise ValueError(
                    "CATEGORICAL fields require CATEGORICAL distribution."
                )
            raw_values = values.get("values", "").strip()
            if raw_values:
                parsed_values = self._json_array(raw_values, "values")
                if not parsed_values:
                    raise ValueError("values must not be an empty array.")
                parameters["values"] = parsed_values

            raw_weights = values.get("weights", "").strip()
            if raw_weights:
                parsed_weights = self._json_array(raw_weights, "weights")
                weight_errors = validate_categorical_weights(
                    parameters.get("values"), parsed_weights
                )
                if weight_errors:
                    raise ValueError(weight_errors[0])
                parameters["weights"] = parsed_weights

        has_configuration = any(
            (strategy, distribution, generator, parameters)
        )
        if not has_configuration:
            return None

        generation: dict[str, Any] = {}
        if strategy:
            generation["strategy"] = strategy
        if distribution:
            generation["distribution"] = distribution
        if generator:
            generation["generator"] = generator
        if parameters:
            generation["parameters"] = parameters

        return generation
