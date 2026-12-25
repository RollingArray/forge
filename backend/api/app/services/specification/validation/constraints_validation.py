"""
Constraint Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate specification constraints against entity fields and types.

Responsibilities:
-----------------
- Validate constraint declarations and referenced fields.
- Enforce supported operators for field types.
- Validate numeric comparison values.
- Emit constraint validation findings.
"""
from app.constants import specification_vocabulary as specification_codes

from decimal import Decimal, InvalidOperation

from app.constants.specification_vocabulary import (
    CONSTRAINT_OPERATORS_BY_FIELD_TYPE,
    NUMERIC_FIELD_TYPES,
)


def validate_constraints(
    specification: dict,
    entity_names: set[str],
    fields_by_entity: dict[str, set[str]],
    field_types_by_entity: dict[str, dict[str, str]],
    add,
) -> None:
    supported_operators = CONSTRAINT_OPERATORS_BY_FIELD_TYPE

    constraints = specification.get("constraints", [])

    for index, constraint in enumerate(constraints, start=1):
        if not isinstance(constraint, dict):
            add(
                "error",
                "Constraint",
                "Invalid constraint definition",
                f"Constraint entry {index} must be an object.",
            )
            continue

        entity = str(constraint.get("entity", "")).strip()
        field = str(constraint.get("field", "")).strip()
        operator = constraint.get("operator")
        value = constraint.get("value")
        field_type = field_types_by_entity.get(entity, {}).get(field)
        reason = None

        if not entity:
            reason = "constraint entity is required."
        elif entity not in entity_names:
            reason = f"referenced entity '{entity}' does not exist."
        elif not field:
            reason = "constraint field is required."
        elif field not in fields_by_entity.get(entity, set()):
            reason = (
                f"referenced field '{entity}.{field}' does not exist."
            )
        elif (
            not isinstance(operator, str)
            or operator not in supported_operators.get(field_type, set())
        ):
            reason = (
                f"operator {operator!r} is not supported for "
                f"field type {field_type!r}."
            )
        elif "value" not in constraint:
            reason = "comparison value is required."

        if reason is None and field_type in NUMERIC_FIELD_TYPES:
            try:
                if isinstance(value, bool) or value is None:
                    raise ValueError(
                        "Boolean or null values are not numeric."
                    )

                if field_type == specification_codes.FIELD_TYPE_DECIMAL:
                    if not isinstance(value, str):
                        raise ValueError(
                            "DECIMAL constraint values must be strings."
                        )
                    number = Decimal(value)
                else:
                    number = Decimal(str(value))

                if not number.is_finite():
                    raise ValueError("Value must be finite.")

                if (
                    field_type == specification_codes.FIELD_TYPE_INTEGER
                    and number != number.to_integral_value()
                ):
                    raise ValueError("Value must be an integer.")

            except (InvalidOperation, TypeError, ValueError):
                reason = (
                    "comparison value must be a valid "
                    f"{'decimal string' if field_type == specification_codes.FIELD_TYPE_DECIMAL else 'integer'}."
                )

        if reason is None:
            add(
                "passed",
                "Constraint",
                "Constraint is valid",
                f"{entity}.{field} {operator} {value}".strip(),
                entity,
                field,
            )
        else:
            add(
                "error",
                "Constraint",
                "Invalid constraint",
                f"{entity or 'Unknown'}.{field or 'Unknown'} {reason}",
                entity or None,
                field or None,
            )
