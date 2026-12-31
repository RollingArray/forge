"""
specification_csv_replacement_generation.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Convert field generation configuration.

Responsibilities:
-----------------
- Parse generation strategies and parameters.
- Validate generation parameter values.
- Preserve existing generation configuration semantics.
"""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes

import copy
import json
from typing import Any

from app.constants.specification_vocabulary import FieldType

from app.services.specification.csv.replacement.errors import _SpecificationCsvConversionError
from app.services.shared.validation.categorical_weights import (
    validate_categorical_weights,
)
from app.services.shared.relationships.endpoint import (
    normalize_foreign_key_mappings,
    resolve_relationship_mapping,
)

class ReplacementGenerationMixin:
    def _convert_generation(
        self,
        values: dict[str, str],
        old_field: dict[str, Any],
        row_number: int,
        field_type: FieldType,
    ) -> dict[str, Any]:
        old_generation = old_field.get("generation")
        generation = (
            copy.deepcopy(old_generation)
            if isinstance(old_generation, dict)
            else {}
        )

        old_parameters = generation.get("parameters")
        parameters = (
            copy.deepcopy(old_parameters)
            if isinstance(old_parameters, dict)
            else {}
        )

        for column, parameter in self.PARAMETER_COLUMNS.items():
            raw_text = values.get(column, "")
            text = (
                raw_text
                if column == "pattern"
                else raw_text.strip()
            )

            if not text.strip():
                parameters.pop(parameter, None)
                continue

            if column in {"values", "weights"}:
                try:
                    value = json.loads(text)
                except json.JSONDecodeError as exc:
                    raise _SpecificationCsvConversionError(
                        "fields_and_keys",
                        row_number,
                        column,
                        f"{column} must be valid JSON.",
                    ) from exc
                if not isinstance(value, list):
                    raise _SpecificationCsvConversionError(
                        "fields_and_keys",
                        row_number,
                        column,
                        f"{column} must be a JSON array.",
                    )
            elif column in {
                "minimum_length", "maximum_length", "precision", "scale"
            }:
                try:
                    value = int(text)
                except ValueError as exc:
                    raise _SpecificationCsvConversionError(
                        "fields_and_keys",
                        row_number,
                        column,
                        f"{column} must be an integer.",
                    ) from exc
            elif column in {"minimum", "maximum"}:
                if field_type == specification_codes.FIELD_TYPE_INTEGER:
                    try:
                        value = int(text)
                    except ValueError as exc:
                        raise _SpecificationCsvConversionError(
                            "fields_and_keys",
                            row_number,
                            column,
                            f"{column} must be a whole number for INTEGER fields.",
                        ) from exc
                else:
                    # DECIMAL bounds must remain strings to preserve precision.
                    value = text
            else:
                value = text

            parameters[parameter] = value

            if column == "weights":
                weight_errors = validate_categorical_weights(
                    parameters.get("values"), value
                )
                if weight_errors:
                    raise _SpecificationCsvConversionError(
                        "fields_and_keys",
                        row_number,
                        "weights",
                        weight_errors[0],
                    )

        for column, key in (
            ("generation_strategy", "strategy"),
            ("distribution", "distribution"),
            ("generator", "generator"),
        ):
            text = values.get(column, "").strip()
            if text:
                generation[key] = text.upper()
            else:
                generation.pop(key, None)

        if parameters:
            generation["parameters"] = parameters
        elif "parameters" in generation:
            generation.pop("parameters", None)

        return generation
