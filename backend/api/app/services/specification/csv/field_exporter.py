"""
Specification CSV Field Exporter

Author:
-------
Ranjoy Sen

Purpose:
--------
Converts specification fields and identity definitions into the
fields_and_keys CSV section.

Responsibilities:
-----------------
- Validate field, identity and generation structures.
- Export composite identity positions and identity strategies.
- Export sequential identity starting numbers.
- Preserve generation parameters and semantic configuration.
"""

from collections.abc import Mapping
from typing import Any

from app.constants.specification_vocabulary import IDENTITY_STRATEGY_SEQUENTIAL_ID


class SpecificationCsvFieldExporter:
    """Export the fields_and_keys CSV section."""

    def __init__(
        self,
        *,
        collection,
        text,
        json_value,
        generation_parameter_columns,
    ) -> None:
        self._collection = collection
        self._text = text
        self._json = json_value
        self._generation_parameter_columns = generation_parameter_columns

    def export(self, specification: Mapping[str, Any]) -> list[dict]:
            entities = self._collection(specification, "entities")
            rows = []

            for entity in entities:
                entity_name = self._text(entity.get("name"))
                identity = entity.get("identity") or {}
                if not isinstance(identity, Mapping):
                    raise ValueError(
                        f"Entity {entity_name!r} has invalid identity data."
                    )

                identity_fields = identity.get("fields") or []
                if not isinstance(identity_fields, list):
                    raise ValueError(
                        f"Entity {entity_name!r} identity.fields must be a list."
                    )

                identity_positions = {
                    field_name: position
                    for position, field_name in enumerate(identity_fields, start=1)
                }

                fields = entity.get("fields") or []
                if not isinstance(fields, list):
                    raise ValueError(
                        f"Entity {entity_name!r} fields must be a list."
                    )

                for field in fields:
                    if not isinstance(field, Mapping):
                        raise ValueError(
                            f"Entity {entity_name!r} contains a non-object field."
                        )

                    field_name = self._text(field.get("name"))
                    generation = field.get("generation") or {}
                    if not isinstance(generation, Mapping):
                        raise ValueError(
                            f"Field {entity_name}.{field_name} has invalid generation data."
                        )

                    parameters = generation.get("parameters") or {}
                    if not isinstance(parameters, Mapping):
                        raise ValueError(
                            f"Field {entity_name}.{field_name} generation.parameters "
                            "must be an object."
                        )

                    row = {
                        "entity": entity_name,
                        "field": field_name,
                        "type": self._text(field.get("type")),
                        "identity_position": self._text(
                            identity_positions.get(field_name)
                        ),
                        "identity_strategy": self._text(
                            (field.get("identity") or {}).get("strategy")
                            if isinstance(field.get("identity") or {}, Mapping)
                            else None
                        ),
                        "identity_start": self._text(
                            (field.get("identity") or {}).get("start", 1)
                            if isinstance(field.get("identity") or {}, Mapping)
                            and (field.get("identity") or {}).get("strategy") == IDENTITY_STRATEGY_SEQUENTIAL_ID
                            else None
                        ),
                        "generation_strategy": self._text(generation.get("strategy")),
                        "distribution": self._text(generation.get("distribution")),
                        "generator": self._text(generation.get("generator")),
                    }

                    for column in self._generation_parameter_columns:
                        value = parameters.get(column)
                        if column in {"values", "weights"} and value is not None:
                            row[column] = self._json(value)
                        else:
                            row[column] = self._text(value)

                    row["semantic_description"] = self._text(
                        parameters.get("description")
                    )
                    row["semantic_mode"] = self._text(parameters.get("mode"))

                    rows.append(row)

            return rows
