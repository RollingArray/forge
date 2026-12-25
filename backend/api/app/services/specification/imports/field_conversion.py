"""
ImportFieldConversion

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

from app.constants.specification_vocabulary import (
    IDENTITY_STRATEGY_SEQUENTIAL_ID,
    IDENTITY_STRATEGY_VALUES,
)


class ImportFieldConversionMixin:
    def _convert_fields(
        self,
        parsed: dict[str, Any],
        issues: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        converted = []

        for row in parsed["rows"]:
            number = row["row_number"]
            values = row["values"]
            entity_name = self._required_text(values, "entity")
            field_name = self._required_text(values, "field")
            field_type = self._required_text(values, "type").upper()

            if not entity_name or not field_name:
                self._issue(
                    issues, "fields_and_keys", number, None,
                    "Entity and field names are required.",
                )
                continue

            if field_type not in self.FIELD_TYPES:
                self._issue(
                    issues, "fields_and_keys", number, "type",
                    f"Unsupported field type: {field_type!r}.",
                )
                continue

            field: dict[str, Any] = {
                "name": field_name,
                "type": field_type,
            }

            identity_strategy = values.get(
                "identity_strategy", ""
            ).strip().upper()
            identity_start_text = values.get("identity_start", "").strip()

            if identity_strategy:
                if identity_strategy not in IDENTITY_STRATEGY_VALUES:
                    self._issue(
                        issues, "fields_and_keys", number,
                        "identity_strategy",
                        "Must be UUID or SEQUENTIAL_ID.",
                    )
                    continue
                if field_type != specification_codes.FIELD_TYPE_IDENTIFIER:
                    self._issue(
                        issues, "fields_and_keys", number,
                        "identity_strategy",
                        "identity_strategy is only supported for IDENTIFIER fields.",
                    )
                    continue

                identity = {"strategy": identity_strategy}
                if identity_strategy == IDENTITY_STRATEGY_SEQUENTIAL_ID:
                    try:
                        identity_start = (
                            int(identity_start_text)
                            if identity_start_text else 1
                        )
                    except ValueError:
                        self._issue(
                            issues, "fields_and_keys", number,
                            "identity_start",
                            "Must be a positive whole number.",
                        )
                        continue

                    if identity_start < 1:
                        self._issue(
                            issues, "fields_and_keys", number,
                            "identity_start",
                            "Must be a positive whole number.",
                        )
                        continue

                    identity["start"] = identity_start
                elif identity_start_text:
                    self._issue(
                        issues, "fields_and_keys", number,
                        "identity_start",
                        "identity_start is only valid for SEQUENTIAL_ID.",
                    )
                    continue

                field["identity"] = identity
            elif identity_start_text:
                self._issue(
                    issues, "fields_and_keys", number,
                    "identity_start",
                    "identity_start requires identity_strategy SEQUENTIAL_ID.",
                )
                continue

            try:
                identity_position = self._optional_integer(
                    values.get("identity_position", ""),
                    minimum=1,
                )
            except ValueError as exc:
                self._issue(
                    issues, "fields_and_keys", number,
                    "identity_position", str(exc),
                )
                continue

            try:
                generation = self._convert_generation(
                    field_type=field_type,
                    values=values,
                )
            except ValueError as exc:
                self._issue(
                    issues, "fields_and_keys", number, None, str(exc)
                )
                continue

            if generation is not None:
                field["generation"] = generation

            converted.append({
                "row_number": number,
                "entity": entity_name,
                "field": field,
                "identity_position": identity_position,
            })

        return converted
