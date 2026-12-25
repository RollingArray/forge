"""Entity Local Identity Values

Author:
-------
Ranjoy Sen

Purpose:
--------
Builds and validates locally generated identity values for entity fields.

Responsibilities:
-----------------
- Derive valid local identity domains from field specifications.
- Validate uniqueness of generated identity keys across entity rows.
- Raise the configured generation error when identity constraints fail."""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes
from decimal import Decimal
from typing import Any

from app.constants.specification_vocabulary import INTEGER_DISTRIBUTIONS

def local_identity_values(*, field: dict[str, Any], target_rows: int, error_type) -> range | list[Any]:
    """Return the validated domain for a locally generated identity field."""
    generation = field.get('generation') or {}
    identity = field.get('identity') or {}
    generation_strategy = generation.get('strategy')
    identity_strategy = identity.get('strategy')
    distribution = generation.get('distribution')
    parameters = generation.get('parameters') or {}
    field_name = field.get('name', 'FIELD')
    if field.get('type') == specification_codes.FIELD_TYPE_IDENTIFIER and identity_strategy == specification_codes.IDENTITY_STRATEGY_SEQUENTIAL_ID:
        start = identity.get('start', 1)
        if isinstance(start, bool) or not isinstance(start, int) or start < 1:
            raise error_type(
                f'Sequential identity start for {field_name} must be a positive integer.'
            )
        return range(start, start + target_rows)
    if generation_strategy == specification_codes.GENERATION_STRATEGY_RANDOM and distribution == specification_codes.DISTRIBUTION_CATEGORICAL:
        values = parameters.get('values')
        if not isinstance(values, list) or not values:
            raise error_type(f'Categorical identity field {field_name} requires a non-empty values list.')
        unique_values = []
        for value in values:
            if value not in unique_values:
                unique_values.append(value)
        return unique_values
    if field.get('type') == specification_codes.FIELD_TYPE_INTEGER and generation_strategy == specification_codes.GENERATION_STRATEGY_RANDOM and (distribution in INTEGER_DISTRIBUTIONS):
        minimum = parameters.get('minimum')
        maximum = parameters.get('maximum')
        if minimum is None or maximum is None or isinstance(minimum, bool) or isinstance(maximum, bool):
            raise error_type(f'Integer identity field {field_name} requires numeric minimum and maximum bounds.')
        try:
            minimum_decimal = Decimal(str(minimum))
            maximum_decimal = Decimal(str(maximum))
        except (ArithmeticError, TypeError, ValueError):
            raise error_type(f'Integer identity field {field_name} has invalid bounds.') from None
        if not minimum_decimal.is_finite() or not maximum_decimal.is_finite():
            raise error_type(f'Integer identity field {field_name} bounds must be finite.')
        if minimum_decimal != minimum_decimal.to_integral_value() or maximum_decimal != maximum_decimal.to_integral_value():
            raise error_type(f'Integer identity field {field_name} bounds must be whole numbers.')
        if minimum_decimal > maximum_decimal:
            raise error_type(f'Integer identity field {field_name} minimum cannot exceed maximum.')
        return range(int(minimum_decimal), int(maximum_decimal) + 1)
    raise error_type(f'Unsupported locally generated identity field: {field_name}')

def validate_identity_uniqueness(*, entity_name: str, rows: list[dict[str, Any]], identity_fields: tuple[str, ...], error_type) -> None:
    """Ensure generated identity keys are unique."""
    if not identity_fields:
        return
    keys = {tuple((row[field] for field in identity_fields)) for row in rows}
    if len(keys) != len(rows):
        raise error_type(f'Duplicate identity detected for {entity_name}: {identity_fields}')
