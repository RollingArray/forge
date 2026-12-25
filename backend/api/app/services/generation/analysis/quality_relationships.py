"""File: quality_relationships.py
Generation Quality Implementation

Author:
-------
Ranjoy Sen

Purpose:
--------
Measure generated relationship fidelity.

Responsibilities:
-----------------
- Evaluate relationship characteristics.
- Inspect generated relationship artifacts.
- Report relationship fidelity findings.
"""

from __future__ import annotations
import logging
from collections import Counter
from typing import Any, Callable

from app.constants.specification_vocabulary import (
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RELATIONSHIP_TYPE_MANY_TO_MANY,
    RELATIONSHIP_TYPE_ONE_TO_ONE,
)

from app.models.relationship_resolution_status_model import RelationshipResolutionStatus
from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.planning.planner import GenerationPlan


class QualityRelationshipsMixin:
    def analyze_relationship_fidelity(
        self,
        *,
        specification: dict[str, Any],
        plan: GenerationPlan,
        data_model_id: str,
        job_id: str,
    ) -> dict[str, Any]:
        """Measure observed fidelity of grouped relationships."""

        relationships: dict[str, Any] = {}

        def is_missing_key_value(value: Any) -> bool:
            return value is None or (
                isinstance(value, str) and not value.strip()
            )

        for index, group in enumerate(
            plan.relationship_groups,
            start=1,
        ):
            relationship_type = group.relationship_type.upper()

            if group.resolution_status != RelationshipResolutionStatus.MAPPED:
                if relationship_type == RELATIONSHIP_TYPE_MANY_TO_MANY:
                    measurement_note = (
                        "A direct MANY_TO_MANY declaration does not "
                        "establish a parent-key/child-FK mapping. "
                        "Cardinality and participation require explicit "
                        "association or junction evidence."
                    )
                else:
                    measurement_note = (
                        group.resolution_reason
                        or "A canonical foreign-key mapping could not "
                        "be established for this relationship."
                    )

                relationships[f"relationship_group_{index}"] = {
                    "measurement_status": "not_measurable",
                    "measurement_note": measurement_note,
                    "source_entity": group.source_entity,
                    "target_entity": group.target_entity,
                    "source_fields": list(group.source_fields),
                    "target_fields": list(group.target_fields),
                    "relationship_type": group.relationship_type,
                    "source_participation": group.source_participation,
                    "target_participation": group.target_participation,
                    "resolution_status": group.resolution_status,
                    "resolution_reason": group.resolution_reason,
                }
                continue

            # RelationshipGroup already stores the actual FK parent and
            # child, regardless of declaration direction.
            parent_entity = group.parent_entity
            child_entity = group.child_entity
            parent_fields = group.parent_fields
            child_fields = group.child_fields
            parent_participation = group.parent_participation
            child_participation = group.child_participation

            parent_key_counts: Counter[tuple[Any, ...]] = Counter()
            parent_rows_checked = 0
            parent_rows_with_null_key = 0

            for row in self._artifact_reader.iter_entity_chunks(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=parent_entity,
            ):
                parent_rows_checked += 1
                key = tuple(row[field] for field in parent_fields)

                if any(is_missing_key_value(value) for value in key):
                    parent_rows_with_null_key += 1
                    continue

                parent_key_counts[key] += 1

            parent_keys = set(parent_key_counts)
            duplicate_parent_key_rows = sum(
                count - 1
                for count in parent_key_counts.values()
                if count > 1
            )

            child_counts: Counter[tuple[Any, ...]] = Counter()
            child_rows_checked = 0
            null_reference_rows = 0
            partial_null_reference_rows = 0

            for row in self._artifact_reader.iter_entity_chunks(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=child_entity,
            ):
                child_rows_checked += 1
                key = tuple(row[field] for field in child_fields)
                null_count = sum(is_missing_key_value(value) for value in key)

                if null_count == len(key):
                    null_reference_rows += 1
                    continue

                if null_count:
                    partial_null_reference_rows += 1
                    continue

                child_counts[key] += 1

            matched_child_rows = sum(
                count
                for key, count in child_counts.items()
                if key in parent_keys
            )

            orphan_child_count = sum(
                count
                for key, count in child_counts.items()
                if key not in parent_keys
            )

            children_per_parent = [
                child_counts.get(key, 0)
                for key in parent_keys
            ]
            participating_parent_count = sum(
                count > 0 for count in children_per_parent
            )
            parents_without_children = sum(
                count == 0 for count in children_per_parent
            )
            one_to_one_cardinality_violations = (
                sum(count > 1 for count in children_per_parent)
                if relationship_type == RELATIONSHIP_TYPE_ONE_TO_ONE
                else None
            )

            measurement_notes = []
            if not parent_keys:
                measurement_notes.append(
                    "No usable non-null parent keys were found."
                )
            if duplicate_parent_key_rows:
                measurement_notes.append(
                    "Duplicate parent keys make reference matching "
                    "ambiguous."
                )
            if partial_null_reference_rows:
                measurement_notes.append(
                    "Partially null composite references were excluded "
                    "from matched and orphan counts."
                )

            measurement_status = (
                "inconclusive"
                if not parent_keys or duplicate_parent_key_rows
                else "measured"
            )

            relationships[f"relationship_group_{index}"] = {
                "measurement_status": measurement_status,
                "measurement_note": (
                    " ".join(measurement_notes)
                    if measurement_notes
                    else None
                ),
                "parent_entity": parent_entity,
                "child_entity": child_entity,
                "parent_fields": list(parent_fields),
                "child_fields": list(child_fields),
                "relationship_type": group.relationship_type,
                "parent_participation": parent_participation,
                "child_participation": child_participation,
                "composite": len(parent_fields) > 1,
                "parent_rows_checked": parent_rows_checked,
                "parent_rows_with_null_key": parent_rows_with_null_key,
                "parent_keys": len(parent_keys),
                "duplicate_parent_key_rows": duplicate_parent_key_rows,
                "child_rows_checked": child_rows_checked,
                "child_rows": child_rows_checked,
                "matched_child_rows": matched_child_rows,
                "orphan_child_rows": orphan_child_count,
                "null_reference_rows": null_reference_rows,
                "partial_null_reference_rows": partial_null_reference_rows,
                "mandatory_child_reference_violations": (
                    null_reference_rows + partial_null_reference_rows
                    if child_participation.upper() == RELATIONSHIP_PARTICIPATION_MANDATORY
                    else 0
                ),
                "participating_parent_keys": participating_parent_count,
                "parents_without_children": parents_without_children,
                "parent_participation_rate": (
                    participating_parent_count / len(parent_keys)
                    if parent_keys
                    else None
                ),
                "mandatory_parent_participation_violations": (
                    parents_without_children
                    if parent_participation.upper() == RELATIONSHIP_PARTICIPATION_MANDATORY
                    else 0
                ),
                "minimum_children_per_parent": (
                    min(children_per_parent)
                    if children_per_parent
                    else None
                ),
                "maximum_children_per_parent": (
                    max(children_per_parent)
                    if children_per_parent
                    else None
                ),
                "average_children_per_participating_parent": (
                    sum(
                        count for count in children_per_parent if count > 0
                    ) / participating_parent_count
                    if participating_parent_count
                    else None
                ),
                "one_to_one_cardinality_violations": (
                    one_to_one_cardinality_violations
                ),
            }

        return {
            "relationships_analyzed": len(relationships),
            "relationships": relationships,
        }
