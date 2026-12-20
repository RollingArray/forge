"""
relationship_merger.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Merge relationship definitions.

Responsibilities:
-----------------
- Resolve relationship endpoints.
- Validate compatible foreign-key relationships.
- Detect duplicate and conflicting relationships.
"""

from __future__ import annotations

from typing import Any
from .context import MergeContext


def merge_relationships(service: Any, context: MergeContext) -> None:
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

    for item in converted.get("relationships", []):
                row = item["row_number"]
                source_entity = item["source_entity"]
                target_entity = item["target_entity"]

                if source_entity == target_entity:
                    self._record_issue(
                        issues, "relationships", row,
                        "A relationship must connect two different entities.",
                    )
                    continue

                if (
                    self._entity_by_name(candidate, source_entity) is None
                    or self._entity_by_name(candidate, target_entity) is None
                ):
                    self._record_issue(
                        issues, "relationships", row,
                        f"Unknown relationship entity: {source_entity} or {target_entity}.",
                    )
                    continue

                compatible = [
                    foreign_key
                    for foreign_key in candidate["foreign_keys"]
                    if (
                        foreign_key.get("source", {}).get("entity")
                        == source_entity
                        and foreign_key.get("target", {}).get("entity")
                        == target_entity
                    )
                    or (
                        foreign_key.get("source", {}).get("entity")
                        == target_entity
                        and foreign_key.get("target", {}).get("entity")
                        == source_entity
                    )
                ]

                if len(compatible) != 1:
                    message = (
                        "A relationship requires exactly one foreign key "
                        f"between {source_entity} and {target_entity}; "
                        f"found {len(compatible)}."
                    )
                    self._record_issue(
                        issues, "relationships", row, message
                    )
                    continue

                foreign_key = compatible[0]
                fk_source = foreign_key["source"]
                fk_target = foreign_key["target"]

                if fk_source["entity"] == source_entity:
                    relationship_source = {
                        "entity": fk_source["entity"],
                        "fields": list(fk_source["fields"]),
                    }
                    relationship_target = {
                        "entity": fk_target["entity"],
                        "fields": list(fk_target["fields"]),
                    }
                else:
                    relationship_source = {
                        "entity": fk_target["entity"],
                        "fields": list(fk_target["fields"]),
                    }
                    relationship_target = {
                        "entity": fk_source["entity"],
                        "fields": list(fk_source["fields"]),
                    }

                definition = {
                    "source": relationship_source,
                    "target": relationship_target,
                    "type": item["type"],
                    "source_participation": item["source_participation"],
                    "target_participation": item["target_participation"],
                }
                natural_key = (
                    (
                        relationship_source["entity"],
                        tuple(relationship_source["fields"]),
                    ),
                    (
                        relationship_target["entity"],
                        tuple(relationship_target["fields"]),
                    ),
                    definition["type"],
                )

                if natural_key in seen_relationships:
                    self._record_issue(
                        issues, "relationships", row,
                        "Duplicate relationship row in this import.",
                    )
                    continue
                seen_relationships.add(natural_key)

                if definition in candidate["relationships"]:
                    self._classify(
                        already_present, "relationships", row, definition,
                        "Relationship is already present.",
                    )
                    continue

                candidate["relationships"].append(definition)
                self._classify(
                    additions, "relationships", row, definition,
                    "Relationship will be added.",
                )
