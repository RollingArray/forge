"""
File: domain_validity.py
Domain Validity Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates generated field values against configured categorical domains and numeric bounds.

Responsibilities:
-----------------
- Resolve allowed values and configured domain bounds.
- Convert domain definitions to declared field types.
- Validate generated values against their configured domains.
- Collect domain validation metrics and diagnostics.
"""
from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes

from typing import Any, Callable


def validate_domain_fields(
    *,
    entities: list[dict[str, Any]],
    field_types: dict[str, Any],
    data_model_id: str,
    job_id: str,
    conversion_errors: dict[tuple[str, int, str], dict[str, Any]],
    iter_typed_rows: Callable[..., Any],
    convert_value: Callable[[Any, Any], Any],
    errors: list[str],
) -> dict[str, Any]:
    domain_fields: dict[str, Any] = {}


    for entity in entities:
        entity_name = entity["name"]

        for field in entity.get("fields", []):
            field_name = field["name"]

            generation = field.get("generation") or {}
            generation_parameters = (
                generation.get("parameters") or {}
            )
            distribution = str(
                generation.get("distribution") or ""
            ).strip().upper()

            allowed_values = field.get("allowed_values")

            # Categorical generation values define the field domain.
            if (
                allowed_values is None
                and distribution == specification_codes.DISTRIBUTION_CATEGORICAL
            ):
                allowed_values = generation_parameters.get("values")

            # Explicit domain bounds remain independently supported.
            minimum = field.get("min")
            maximum = field.get("max")

            if (
                allowed_values is None
                and minimum is None
                and maximum is None
            ):
                continue

            field_type = field_types.get(
                entity_name,
                {},
            ).get(field_name)

            typed_allowed_values = None
            typed_minimum = None
            typed_maximum = None

            conversion_error_count = 0

            try:
                if allowed_values is not None:
                    typed_allowed_values = {
                        convert_value(
                            value,
                            field_type,
                        )
                        for value in allowed_values
                    }

                if minimum is not None:
                    typed_minimum = convert_value(
                        minimum,
                        field_type,
                    )

                if maximum is not None:
                    typed_maximum = convert_value(
                        maximum,
                        field_type,
                    )

            except (TypeError, ValueError) as exc:
                conversion_error_count += 1
                errors.append(
                    f"{entity_name}.{field_name}: "
                    f"domain rule conversion failed: {exc}"
                )

                domain_fields[
                    f"{entity_name}.{field_name}"
                ] = {
                    "entity": entity_name,
                    "field": field_name,
                    "allowed_values": allowed_values,
                    "min": minimum,
                    "max": maximum,
                    "rows_checked": 0,
                    "invalid_count": 0,
                    "missing_count": 0,
                    "conversion_error_count": conversion_error_count,
                }
                continue

            rows_checked = 0
            invalid_count = 0
            missing_count = 0

            for row_number, row in enumerate(
                iter_typed_rows(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    entity_name=entity_name,
                    field_types=field_types.get(
                        entity_name,
                        {},
                    ),
                ),
                start=1,
            ):
                rows_checked += 1

                if (
                    entity_name,
                    row_number,
                    field_name,
                ) in conversion_errors:
                    continue

                if field_name not in row:
                    missing_count += 1
                    errors.append(
                        f"{entity_name}.{field_name}: "
                        f"domain field missing at row "
                        f"{row_number}."
                    )
                    continue

                actual = row[field_name]

                valid = True

                if (
                    typed_allowed_values is not None
                    and actual not in typed_allowed_values
                ):
                    valid = False

                if (
                    typed_minimum is not None
                    and actual < typed_minimum
                ):
                    valid = False

                if (
                    typed_maximum is not None
                    and actual > typed_maximum
                ):
                    valid = False

                if not valid:
                    invalid_count += 1
                    errors.append(
                        f"{entity_name}.{field_name}: "
                        f"value {actual!r} violates domain "
                        f"rules at row {row_number}."
                    )

            domain_fields[
                f"{entity_name}.{field_name}"
            ] = {
                "entity": entity_name,
                "field": field_name,
                "allowed_values": allowed_values,
                "min": minimum,
                "max": maximum,
                "rows_checked": rows_checked,
                "invalid_count": invalid_count,
                "missing_count": missing_count,
                "conversion_error_count": conversion_error_count,
            }

    return domain_fields
