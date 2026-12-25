"""
Numeric Generator

Author:
-------
Ranjoy Sen

Purpose:
--------
Generates deterministic INTEGER and DECIMAL values from FORGE field
specifications using a caller-provided random number generator.

Responsibilities:
-----------------
- Validate numeric minimum and maximum bounds.
- Generate integer values using supported distributions.
- Generate decimal values with optional precision and scale.
- Preserve deterministic random-state consumption.
"""

from __future__ import annotations

import random
from decimal import Decimal, localcontext
from typing import Any

from app.constants.specification_vocabulary import (
    DECIMAL_DISTRIBUTIONS,
    DISTRIBUTION_UNIFORM,
    INTEGER_DISTRIBUTIONS,
)

from app.services.shared.numeric.decimal_precision import (
    decimal_to_scaled_integer,
    scaled_integer_to_decimal,
)
from app.services.generation.engine.generation_error import GenerationError


class NumericGenerator:
    """Generate numeric scalar values using a shared random source."""

    def __init__(self, random_source: random.Random) -> None:
        self._random = random_source

    @staticmethod
    def _numeric_bounds(
            *,
            field: dict[str, Any],
            parameters: dict[str, Any],
            field_type: str,
        ) -> tuple[Decimal, Decimal]:
            """Parse and validate finite, ordered numeric bounds."""

            field_name = field.get("name", "FIELD")
            minimum = parameters.get("minimum")
            maximum = parameters.get("maximum")

            if (
                isinstance(minimum, bool)
                or isinstance(maximum, bool)
                or minimum is None
                or maximum is None
            ):
                raise GenerationError(
                    f"{field_type} field requires numeric minimum and maximum: "
                    f"{field_name}"
                )

            try:
                minimum_decimal = Decimal(str(minimum))
                maximum_decimal = Decimal(str(maximum))
            except (ArithmeticError, ValueError, TypeError):
                raise GenerationError(
                    f"{field_type} field requires valid numeric bounds: "
                    f"{field_name}"
                ) from None

            if not minimum_decimal.is_finite() or not maximum_decimal.is_finite():
                raise GenerationError(
                    f"{field_type} field bounds must be finite: {field_name}"
                )

            if minimum_decimal > maximum_decimal:
                raise GenerationError(
                    f"{field_type} field minimum cannot exceed maximum: "
                    f"{field_name}"
                )

            return minimum_decimal, maximum_decimal

    def _generate_integer(
            self,
            *,
            field: dict[str, Any],
        ) -> int:
            """Generate an integer according to its declared distribution."""

            generation = field.get("generation") or {}
            parameters = generation.get("parameters") or {}
            distribution = generation.get("distribution")
            field_name = field.get("name", "FIELD")

            if distribution not in INTEGER_DISTRIBUTIONS:
                raise GenerationError(
                    f"Unsupported integer distribution for {field_name}: "
                    f"{distribution!r}"
                )

            minimum, maximum = self._numeric_bounds(
                field=field,
                parameters=parameters,
                field_type="Integer",
            )

            if (
                minimum != minimum.to_integral_value()
                or maximum != maximum.to_integral_value()
            ):
                raise GenerationError(
                    f"Integer field bounds must be whole numbers: {field_name}"
                )

            return self._random.randint(int(minimum), int(maximum))

    def _generate_decimal(
            self,
            *,
            field: dict[str, Any],
        ) -> Decimal:
            """Generate a decimal according to its declared distribution."""

            generation = field.get("generation") or {}
            parameters = generation.get("parameters") or {}
            distribution = generation.get("distribution")
            field_name = field.get("name", "FIELD")

            if distribution not in DECIMAL_DISTRIBUTIONS:
                raise GenerationError(
                    f"Unsupported decimal distribution for {field_name}: "
                    f"{distribution!r}"
                )

            minimum, maximum = self._numeric_bounds(
                field=field,
                parameters=parameters,
                field_type="Decimal",
            )

            precision_present = "precision" in parameters
            scale_present = "scale" in parameters

            if precision_present != scale_present:
                raise GenerationError(
                    f"DECIMAL precision and scale must be provided together: "
                    f"{field_name}"
                )

            if precision_present:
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
                    raise GenerationError(
                        f"Invalid DECIMAL precision or scale for {field_name}."
                    )

                minimum_units = decimal_to_scaled_integer(minimum, scale)
                maximum_units = decimal_to_scaled_integer(maximum, scale)

                if minimum_units is None or maximum_units is None:
                    raise GenerationError(
                        f"DECIMAL bounds cannot be represented at scale "
                        f"{scale}: {field_name}"
                    )

                if (
                    abs(minimum_units) >= 10 ** precision
                    or abs(maximum_units) >= 10 ** precision
                ):
                    raise GenerationError(
                        f"DECIMAL bounds exceed precision {precision} "
                        f"at scale {scale}: {field_name}"
                    )

                if minimum_units == maximum_units:
                    return scaled_integer_to_decimal(minimum_units, scale)

                if distribution == DISTRIBUTION_UNIFORM:
                    generated_units = self._random.randint(
                        minimum_units,
                        maximum_units,
                    )
                    return scaled_integer_to_decimal(generated_units, scale)

                # Bounded normal distribution sampled on the exact decimal grid.
                with localcontext() as context:
                    context.prec = max(
                        28,
                        len(
                            str(max(abs(minimum_units), abs(maximum_units)))
                        ) + 24,
                    )

                    midpoint = (
                        Decimal(minimum_units) + Decimal(maximum_units)
                    ) / Decimal("2")

                    standard_deviation = (
                        Decimal(maximum_units - minimum_units) / Decimal("6")
                    )

                    while True:
                        standard_normal = Decimal(
                            str(self._random.gauss(0.0, 1.0))
                        )
                        candidate_units = int(
                            (
                                midpoint
                                + standard_deviation * standard_normal
                            ).to_integral_value()
                        )

                        if minimum_units <= candidate_units <= maximum_units:
                            return scaled_integer_to_decimal(
                                candidate_units,
                                scale,
                            )

            if minimum == maximum:
                return minimum

            if distribution == DISTRIBUTION_UNIFORM:
                return minimum + (maximum - minimum) * Decimal(
                    str(self._random.random())
                )

            # Bounded normal distribution centred on the range midpoint.
            # A standard deviation of one-sixth of the range places the
            # bounds approximately three standard deviations from the mean.
            # Resampling preserves the bounds without clipping values.
            midpoint = (minimum + maximum) / Decimal("2")
            standard_deviation = (maximum - minimum) / Decimal("6")

            while True:
                standard_normal = Decimal(
                    str(self._random.gauss(0.0, 1.0))
                )
                candidate = midpoint + standard_deviation * standard_normal

                if minimum <= candidate <= maximum:
                    return candidate
