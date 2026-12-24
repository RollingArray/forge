"""
specification_csv_replacement_entity.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Convert replacement entity rows.

Responsibilities:
-----------------
- Validate replacement entity rows.
- Resolve existing entity definitions.
- Preserve entity population and identity information.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from app.models.population_scaling_model import POPULATION_SCALING_VALUES

from app.services.specification.csv.replacement.errors import _SpecificationCsvConversionError
from app.services.shared.relationships.endpoint import (
    normalize_foreign_key_mappings,
    resolve_relationship_mapping,
)

class ReplacementEntityMixin:
    def _convert_entities(
        self,
        parsed: dict[str, Any],
        existing: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
        old_entities = {
            item.get("name"): item
            for item in existing.get("entities", [])
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        }

        entities: list[dict[str, Any]] = []
        lookup: dict[str, dict[str, Any]] = {}

        for row in parsed["rows"]:
            values = row["values"]
            name = values.get("entity", "").strip()
            if not name:
                raise _SpecificationCsvConversionError(
                    section="entities",
                    row=row["row_number"],
                    column="entity",
                    message="entity name is required.",
                )
            if name in lookup:
                raise _SpecificationCsvConversionError(
                    section="entities",
                    row=row["row_number"],
                    column="entity",
                    message=f"duplicate entity name: {name!r}.",
                )

            old = old_entities.get(name, {})
            entity = copy.deepcopy(old)
            entity["name"] = name

            description = values.get("description", "")
            if description:
                entity["description"] = description
            elif entity.get("description") == "":
                pass
            else:
                entity.pop("description", None)

            population = entity.get("population")
            if not isinstance(population, dict):
                population = {}

            count_text = values.get("population_count", "").strip()
            scaling_text = values.get("population_scaling", "").strip()

            if count_text:
                try:
                    count = int(count_text)
                except ValueError as exc:
                    raise _SpecificationCsvConversionError(
                        section="entities",
                        row=row["row_number"],
                        column="population_count",
                        message="population_count must be a whole number.",
                    ) from exc
                if count < 0:
                    raise _SpecificationCsvConversionError(
                        section="entities",
                        row=row["row_number"],
                        column="population_count",
                        message="population_count cannot be negative.",
                    )
                population["count"] = count
            else:
                population.pop("count", None)

            if scaling_text:
                scaling = scaling_text.upper()
                if scaling not in POPULATION_SCALING_VALUES:
                    raise _SpecificationCsvConversionError(
                        section="entities",
                        row=row["row_number"],
                        column="population_scaling",
                        message=(
                            "population_scaling must be FIXED or SCALABLE."
                        ),
                    )
                population["scaling"] = scaling
            else:
                population.pop("scaling", None)

            if population or "population" in old:
                entity["population"] = population
            else:
                entity.pop("population", None)

            # Rebuild CSV-managed field and identity content below.
            entity["fields"] = []
            identity = entity.get("identity")
            entity["identity"] = (
                copy.deepcopy(identity) if isinstance(identity, dict) else {}
            )
            entity["identity"]["fields"] = []

            entities.append(entity)
            lookup[name] = entity

        return entities, lookup
