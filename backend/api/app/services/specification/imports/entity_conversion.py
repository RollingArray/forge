"""
ImportEntityConversion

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

from typing import Any

from app.models.population_scaling_model import PopulationScaling

from app.constants.specification_vocabulary import RELATIONSHIP_PARTICIPATION_MANDATORY


class ImportEntityConversionMixin:
    def _convert_entities(
        self,
        parsed: dict[str, Any],
        issues: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        converted = []

        for row in parsed["rows"]:
            number = row["row_number"]
            values = row["values"]
            name = self._required_text(values, "entity")

            if not name:
                self._issue(
                    issues, "entities", number, "entity",
                    "Entity name is required.",
                )
                continue

            entity: dict[str, Any] = {
                "name": name,
                "description": values.get("description", "").strip(),
            }

            count_text = values.get("population_count", "")
            scaling_text = values.get("population_scaling", "").upper()

            try:
                count = self._optional_integer(count_text, minimum=0)
            except ValueError as exc:
                self._issue(
                    issues, "entities", number, "population_count", str(exc)
                )
                continue

            if scaling_text and scaling_text not in self.POPULATION_SCALING:
                self._issue(
                    issues, "entities", number, "population_scaling",
                    "Must be FIXED or SCALABLE.",
                )
                continue

            if count is not None or scaling_text:
                entity["population"] = {
                    "count": 100 if count is None else count,
                    "scaling": scaling_text or PopulationScaling.SCALABLE.value,
                }

            converted.append({
                "row_number": number,
                "definition": entity,
            })

        return converted

    def _convert_foreign_keys(
        self,
        parsed: dict[str, Any],
        issues: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        converted = []

        for row in parsed["rows"]:
            number = row["row_number"]
            values = row["values"]
            source_entity = self._required_text(values, "source_entity")
            target_entity = self._required_text(values, "target_entity")

            try:
                source_fields = self._json_array(
                    values.get("source_fields", ""), "source_fields"
                )
            except ValueError as exc:
                self._issue(
                    issues, "foreign_keys", number, "source_fields", str(exc)
                )
                continue

            if not source_entity or not target_entity:
                self._issue(
                    issues, "foreign_keys", number, None,
                    "Source and target entity names are required.",
                )
                continue
            if not source_fields or any(
                not isinstance(name, str) or not name.strip()
                for name in source_fields
            ):
                self._issue(
                    issues, "foreign_keys", number, "source_fields",
                    "source_fields must be a non-empty JSON array of field names.",
                )
                continue
            source_fields = [name.strip() for name in source_fields]
            if len(source_fields) != len(set(source_fields)):
                self._issue(
                    issues, "foreign_keys", number, "source_fields",
                    "source_fields must not contain duplicates.",
                )
                continue

            name = (
                f"FK_{source_entity}_"
                f"{'_'.join(source_fields)}_{target_entity}"
            )
            converted.append({
                "row_number": number,
                "definition": {
                    "name": name,
                    "source": {
                        "entity": source_entity,
                        "fields": source_fields,
                    },
                    "target": {
                        "entity": target_entity,
                        "fields": [],
                    },
                },
            })

        return converted

    def _convert_relationships(
        self,
        parsed: dict[str, Any],
        issues: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        converted = []

        for row in parsed["rows"]:
            number = row["row_number"]
            values = row["values"]
            source_entity = self._required_text(values, "source_entity")
            target_entity = self._required_text(values, "target_entity")
            relationship_type = self._required_text(
                values, "type"
            ).upper()
            source_participation = (
                values.get("source_participation", "").strip().upper()
                or RELATIONSHIP_PARTICIPATION_MANDATORY
            )
            target_participation = (
                values.get("target_participation", "").strip().upper()
                or RELATIONSHIP_PARTICIPATION_MANDATORY
            )

            row_errors = []
            if not source_entity or not target_entity:
                row_errors.append("Source and target entity names are required.")
            if relationship_type not in self.RELATIONSHIP_TYPES:
                row_errors.append(
                    f"Unsupported relationship type: {relationship_type!r}."
                )
            if source_participation not in self.PARTICIPATION_TYPES:
                row_errors.append(
                    "source_participation must be MANDATORY or OPTIONAL."
                )
            if target_participation not in self.PARTICIPATION_TYPES:
                row_errors.append(
                    "target_participation must be MANDATORY or OPTIONAL."
                )

            if row_errors:
                for message in row_errors:
                    self._issue(
                        issues, "relationships", number, None, message
                    )
                continue

            converted.append({
                "row_number": number,
                "source_entity": source_entity,
                "target_entity": target_entity,
                "type": relationship_type,
                "source_participation": source_participation,
                "target_participation": target_participation,
            })

        return converted

    def _convert_constraints(
        self,
        parsed: dict[str, Any],
        issues: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        converted = []

        for row in parsed["rows"]:
            number = row["row_number"]
            values = row["values"]
            entity = self._required_text(values, "entity")
            field = self._required_text(values, "field")
            operator = self._required_text(values, "operator")
            raw_value = values.get("value", "").strip()

            if not entity or not field or not operator or not raw_value:
                self._issue(
                    issues, "constraints", number, None,
                    "Entity, field, operator, and value are required.",
                )
                continue
            if operator not in self.CONSTRAINT_OPERATORS:
                self._issue(
                    issues, "constraints", number, "operator",
                    f"Unsupported constraint operator: {operator!r}.",
                )
                continue

            converted.append({
                "row_number": number,
                "entity": entity,
                "field": field,
                "operator": operator,
                "raw_value": raw_value,
            })

        return converted
