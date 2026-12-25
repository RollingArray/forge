"""
entity_merger.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Merge specification entities.

Responsibilities:
-----------------
- Validate and merge entity definitions.
- Track duplicate entity rows.
- Record additions, conflicts, and issues.
"""

from __future__ import annotations

from typing import Any

from app.models.population_scaling_model import PopulationScaling

from .context import MergeContext


def merge_entities(service: Any, context: MergeContext) -> None:
    self = service
    candidate = context.candidate
    converted = context.converted
    additions = context.additions
    already_present = context.already_present
    conflicts = context.conflicts
    issues = context.issues
    seen_entities = context.seen_entities
    seen_fields = context.seen_fields
    seen_foreign_keys = context.seen_foreign_keys
    seen_relationships = context.seen_relationships
    seen_constraints = context.seen_constraints
    identity_positions = context.identity_positions
    identity_members = context.identity_members

    for item in converted.get("entities", []):
                row = item["row_number"]
                definition = item["definition"]
                name = definition["name"]

                if name in seen_entities:
                    self._record_issue(
                        issues, "entities", row,
                        f"Duplicate entity row in this import: {name}.",
                    )
                    continue
                seen_entities.add(name)

                existing = self._entity_by_name(candidate, name)
                if existing is not None:
                    differences = []
                    supplied_description = definition.get("description", "")
                    if supplied_description and (
                        existing.get("description", "") != supplied_description
                    ):
                        differences.append("description")

                    supplied_population = definition.get("population")
                    if supplied_population is not None:
                        current_population = existing.get("population") or {}
                        for key, value in supplied_population.items():
                            if current_population.get(key) != value:
                                differences.append(f"population.{key}")

                    if differences:
                        message = (
                            f"Entity {name} already exists with different "
                            f"{', '.join(differences)}. Existing values were preserved."
                        )
                        self._classify(
                            conflicts, "entities", row, definition, message
                        )
                        self._record_issue(issues, "entities", row, message)
                    else:
                        self._classify(
                            already_present, "entities", row, definition,
                            f"Entity {name} is already present.",
                        )
                    continue

                new_entity = {
                    "name": name,
                    "description": definition.get("description", ""),
                    "fields": [],
                    "population": definition.get(
                        "population",
                        {"count": 100, "scaling": PopulationScaling.SCALABLE.value},
                    ),
                }
                candidate["entities"].append(new_entity)
                self._classify(
                    additions, "entities", row, new_entity,
                    f"Entity {name} will be added.",
                )
