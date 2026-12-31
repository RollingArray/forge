"""
Field Generation Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate field-level generation and identity configuration before it is
accepted into a FORGE specification.

Responsibilities:
-----------------
- Validate field generation strategy and configuration.
- Validate identity strategy and sequential starting values.
- Check field-level generation parameters and constraints.
- Report configuration errors with actionable validation messages.
"""
from app.constants import specification_vocabulary as specification_codes

from decimal import Decimal, InvalidOperation
from typing import Any

from app.constants.specification_vocabulary import (
    DECIMAL_DISTRIBUTIONS,
    FIELD_TYPES,
    INTEGER_DISTRIBUTIONS,
    NUMERIC_FIELD_TYPES,
    SEMANTIC_MODES,
    STRING_CHARACTER_SETS,
)
from app.services.shared.numeric.decimal_precision import decimal_to_scaled_integer
from app.services.shared.patterns.parser import validate_pattern


def _finite_number(value: Any) -> Decimal | None:
    """Return a finite decimal value, excluding booleans and invalid inputs."""
    if isinstance(value, bool) or value is None:
        return None

    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None

    return number if number.is_finite() else None


def validate_categorical_weights(
    values: Any,
    weights: Any,
) -> list[str]:
    """Validate optional categorical weights against their configured values."""
    if not isinstance(values, list) or not values:
        return ["CATEGORICAL weights require a non-empty values list."]

    if not isinstance(weights, list) or len(weights) != len(values):
        return [
            "CATEGORICAL weights must be a list matching the values list length."
        ]

    numeric_weights = [_finite_number(weight) for weight in weights]

    if any(
        weight is None or weight < 0
        for weight in numeric_weights
    ):
        return [
            "CATEGORICAL weights must contain finite non-negative numbers."
        ]

    if not any(weight > 0 for weight in numeric_weights):
        return [
            "CATEGORICAL weights must contain at least one positive value."
        ]

    return []


def validate_field_generation(
    field: dict[str, Any],
    *,
    require_generation: bool = True,
) -> list[str]:
    """Return generation-configuration errors for one canonical field."""

    if not isinstance(field, dict):
        return ["Field definition must be an object."]

    field_type = field.get("type")
    identity = field.get("identity")
    generation = field.get("generation")

    if identity is not None and not isinstance(identity, dict):
        return ["identity must be an object."]

    if generation is not None and not isinstance(generation, dict):
        return ["generation must be an object."]

    identity = identity or {}
    generation = generation or {}

    parameters = generation.get("parameters")
    if parameters is not None and not isinstance(parameters, dict):
        return ["parameters must be an object."]
    parameters = parameters or {}

    if not isinstance(field_type, str) or field_type not in FIELD_TYPES:
        return [f"unsupported field type {field_type!r}."]

    errors: list[str] = []

    precision_present = "precision" in parameters
    scale_present = "scale" in parameters

    if field_type != specification_codes.FIELD_TYPE_DECIMAL and (precision_present or scale_present):
        errors.append(
            "precision and scale are only supported for DECIMAL fields."
        )

    elif field_type == specification_codes.FIELD_TYPE_DECIMAL:
        if precision_present != scale_present:
            errors.append(
                "DECIMAL precision and scale must be provided together."
            )
        elif precision_present:
            precision = parameters.get("precision")
            scale = parameters.get("scale")

            if (
                isinstance(precision, bool)
                or not isinstance(precision, int)
                or precision < 1
                or isinstance(scale, bool)
                or not isinstance(scale, int)
                or scale < 0
                or scale > precision
            ):
                errors.append(
                    "DECIMAL precision must be positive and scale must "
                    "be non-negative and no greater than precision."
                )
            else:
                for bound_name in ("minimum", "maximum"):
                    bound = _finite_number(parameters.get(bound_name))
                    if bound is None:
                        continue

                    scaled = decimal_to_scaled_integer(bound, scale)

                    if scaled is None:
                        errors.append(
                            f"DECIMAL {bound_name} cannot be represented "
                            f"at scale {scale}."
                        )
                    elif abs(scaled) >= 10 ** precision:
                        errors.append(
                            f"DECIMAL {bound_name} exceeds precision "
                            f"{precision} at scale {scale}."
                        )

    # FK source fields receive their values through FK assignment. Their
    # configuration structure must still be valid, but scalar generation
    # settings are not required (except IDENTIFIER identity strategy).
    if not require_generation and field_type != specification_codes.FIELD_TYPE_IDENTIFIER:
        return errors

    if field_type == specification_codes.FIELD_TYPE_IDENTIFIER:
        if identity.get("strategy") != specification_codes.IDENTITY_STRATEGY_SEQUENTIAL_ID:
            errors.append("IDENTIFIER requires SEQUENTIAL_ID.")

        start = identity.get("start", 1)
        if (
            isinstance(start, bool)
            or not isinstance(start, int)
            or start < 1
        ):
            errors.append(
                "IDENTIFIER identity.start must be a positive integer."
            )
        return errors

    if field_type == specification_codes.FIELD_TYPE_BOOLEAN:
        if generation.get("strategy") != specification_codes.GENERATION_STRATEGY_RANDOM:
            errors.append("BOOLEAN requires RANDOM.")
        return errors

    generator = generation.get("generator")
    distribution = generation.get("distribution")

    if field_type == specification_codes.FIELD_TYPE_STRING:
        if generation.get("strategy") != specification_codes.GENERATION_STRATEGY_RANDOM:
            errors.append("STRING requires generation.strategy RANDOM.")

        if generator == specification_codes.STRING_GENERATOR_RANDOM_STRING:
            minimum = parameters.get("minimum_length")
            maximum = parameters.get("maximum_length")
            charset = parameters.get("character_set")

            if (
                isinstance(minimum, bool)
                or not isinstance(minimum, int)
                or isinstance(maximum, bool)
                or not isinstance(maximum, int)
                or minimum < 1
                or maximum < minimum
            ):
                errors.append(
                    "RANDOM_STRING requires positive ordered integer "
                    "minimum_length and maximum_length."
                )

            if charset not in STRING_CHARACTER_SETS:
                errors.append(
                    "RANDOM_STRING requires a supported character_set."
                )

        elif generator == specification_codes.STRING_GENERATOR_PATTERN:
            pattern = parameters.get("pattern")
            if not isinstance(pattern, str) or not pattern.strip():
                errors.append("PATTERN requires a non-empty pattern.")
            else:
                errors.extend(validate_pattern(pattern))

        elif generator == specification_codes.STRING_GENERATOR_SEMANTIC:
            description = parameters.get("description")
            mode = parameters.get("mode")

            if not isinstance(description, str) or not description.strip():
                errors.append("SEMANTIC requires a non-empty description.")

            if mode not in SEMANTIC_MODES:
                errors.append("SEMANTIC mode must be UNIQUE or VOCABULARY.")

        else:
            errors.append(
                "STRING requires RANDOM_STRING, PATTERN, or SEMANTIC."
            )

        return errors

    if field_type == specification_codes.FIELD_TYPE_CATEGORICAL:
        values = parameters.get("values")
        if (
            generation.get("strategy") != specification_codes.GENERATION_STRATEGY_RANDOM
            or distribution != specification_codes.DISTRIBUTION_CATEGORICAL
            or not isinstance(values, list)
            or not values
        ):
            errors.append(
                "CATEGORICAL requires RANDOM, CATEGORICAL distribution, "
                "and a non-empty values list."
            )
            return errors

        if "weights" in parameters:
            errors.extend(
                validate_categorical_weights(values, parameters["weights"])
            )

        return errors

    if field_type in NUMERIC_FIELD_TYPES:
        allowed = (
            INTEGER_DISTRIBUTIONS
            if field_type == specification_codes.FIELD_TYPE_INTEGER
            else DECIMAL_DISTRIBUTIONS
        )

        if generation.get("strategy") != specification_codes.GENERATION_STRATEGY_RANDOM or distribution not in allowed:
            errors.append(
                f"{field_type} supports only RANDOM with distributions "
                f"{', '.join(sorted(allowed))}."
            )

        minimum_raw = parameters.get("minimum")
        maximum_raw = parameters.get("maximum")

        if field_type == specification_codes.FIELD_TYPE_DECIMAL and (
            not isinstance(minimum_raw, str)
            or not isinstance(maximum_raw, str)
        ):
            errors.append(
                "DECIMAL minimum and maximum must be decimal strings."
            )
            return errors

        minimum = _finite_number(minimum_raw)
        maximum = _finite_number(maximum_raw)

        if minimum is None or maximum is None:
            errors.append(
                "minimum and maximum must be finite numeric values."
            )
        else:
            if minimum > maximum:
                errors.append("minimum cannot exceed maximum.")

            if field_type == specification_codes.FIELD_TYPE_INTEGER and (
                minimum != minimum.to_integral_value()
                or maximum != maximum.to_integral_value()
            ):
                errors.append("INTEGER bounds must be whole numbers.")

        return errors

    errors.append(f"unsupported field type {field_type!r}.")
    return errors
