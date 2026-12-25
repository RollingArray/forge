"""
specification_csv_replacement_relationship.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Convert replacement relationship rows.

Responsibilities:
-----------------
- Resolve relationship endpoints.
- Validate relationship types and participation.
- Resolve compatible foreign-key mappings.
- Preserve relationship metadata.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from app.constants.specification_vocabulary import (
    MAPPED_RELATIONSHIP_TYPES,
    RELATIONSHIP_PARTICIPATION_MANDATORY,
    RELATIONSHIP_TYPE_MANY_TO_ONE,
    RELATIONSHIP_TYPE_ONE_TO_MANY,
)
from app.services.specification.csv.replacement.errors import _SpecificationCsvConversionError
from app.services.shared.relationships.endpoint import (
    normalize_foreign_key_mappings,
    resolve_relationship_mapping,
)

class ReplacementRelationshipMixin:
    def _convert_relationships(
        self,
        parsed: dict[str, Any],
        foreign_keys: list[dict[str, Any]],
        existing: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        mappings = normalize_foreign_key_mappings(foreign_keys)
        result = []

        for row in parsed["rows"]:
            values = row["values"]
            number = row["row_number"]

            source_entity = values.get("source_entity", "").strip()
            target_entity = values.get("target_entity", "").strip()
            relationship_type = values.get("type", "").strip().upper()
            source_participation = (
                values.get("source_participation", "").strip().upper()
                or RELATIONSHIP_PARTICIPATION_MANDATORY
            )
            target_participation = (
                values.get("target_participation", "").strip().upper()
                or RELATIONSHIP_PARTICIPATION_MANDATORY
            )

            def existing_endpoint_entity(endpoint):
                if isinstance(endpoint, dict):
                    return endpoint.get("entity")
                if isinstance(endpoint, str):
                    return endpoint.split(".", 1)[0]
                return None

            unchanged_matches = [
                old for old in existing
                if isinstance(old, dict)
                and existing_endpoint_entity(old.get("source")) == source_entity
                and existing_endpoint_entity(old.get("target")) == target_entity
                and old.get("type") == relationship_type
                and old.get("source_participation", RELATIONSHIP_PARTICIPATION_MANDATORY)
                    == source_participation
                and old.get("target_participation", RELATIONSHIP_PARTICIPATION_MANDATORY)
                    == target_participation
            ]

            if len(unchanged_matches) == 1:
                result.append(copy.deepcopy(unchanged_matches[0]))
                continue

            if len(unchanged_matches) > 1:
                raise _SpecificationCsvConversionError(
                    "relationships",
                    number,
                    "type",
                    "multiple existing relationships match this declaration.",
                )

            if relationship_type not in MAPPED_RELATIONSHIP_TYPES:
                raise _SpecificationCsvConversionError(
                    "relationships",
                    number,
                    "type",
                    f"unsupported relationship type {relationship_type!r}. "
                    "A new or edited relationship of this type cannot be "
                    "reconstructed from the original CSV format.",
                )

            if relationship_type == RELATIONSHIP_TYPE_MANY_TO_ONE:
                expected = [
                    fk for fk in mappings
                    if fk.child_entity == source_entity
                    and fk.parent_entity == target_entity
                ]
            elif relationship_type == RELATIONSHIP_TYPE_ONE_TO_MANY:
                expected = [
                    fk for fk in mappings
                    if fk.child_entity == target_entity
                    and fk.parent_entity == source_entity
                ]
            else:
                expected = [
                    fk for fk in mappings
                    if (
                        fk.child_entity == source_entity
                        and fk.parent_entity == target_entity
                    ) or (
                        fk.child_entity == target_entity
                        and fk.parent_entity == source_entity
                    )
                ]

            resolved = []

            for fk in expected:
                forward = fk.child_entity == source_entity
                if forward:
                    source_endpoint = {
                        "entity": fk.child_entity,
                        "fields": list(fk.child_fields),
                    }
                    target_endpoint = {
                        "entity": fk.parent_entity,
                        "fields": list(fk.parent_fields),
                    }
                else:
                    source_endpoint = {
                        "entity": fk.parent_entity,
                        "fields": list(fk.parent_fields),
                    }
                    target_endpoint = {
                        "entity": fk.child_entity,
                        "fields": list(fk.child_fields),
                    }

                candidate = {
                    "source": source_endpoint,
                    "target": target_endpoint,
                    "type": relationship_type,
                    "source_participation": source_participation,
                    "target_participation": target_participation,
                }

                resolution = resolve_relationship_mapping(
                    candidate, mappings
                )
                if resolution.is_mapped:
                    resolved.append(candidate)

            if len(resolved) != 1:
                if not resolved:
                    raise _SpecificationCsvConversionError(
                        "relationships",
                        number,
                        "source_entity",
                        "no complete ordered foreign-key mapping supports "
                        f"{source_entity} -> {target_entity} "
                        f"({relationship_type}).",
                    )
                raise _SpecificationCsvConversionError(
                    "relationships",
                    number,
                    "source_entity",
                    "multiple foreign keys support this relationship. "
                    "The original CSV format cannot distinguish them.",
                )

            relationship = resolved[0]

            # Preserve metadata from a matching existing relationship.
            old_matches = []
            for old in existing:
                if not isinstance(old, dict):
                    continue
                if (
                    old.get("type") != relationship_type
                    or old.get("source_participation", RELATIONSHIP_PARTICIPATION_MANDATORY)
                        != source_participation
                    or old.get("target_participation", RELATIONSHIP_PARTICIPATION_MANDATORY)
                        != target_participation
                ):
                    continue

                old_source = old.get("source")
                old_target = old.get("target")

                try:
                    old_resolution = resolve_relationship_mapping(
                        {
                            "source": old_source,
                            "target": old_target,
                            "type": relationship_type,
                            "source_participation": source_participation,
                            "target_participation": target_participation,
                        },
                        mappings,
                    )
                except (ValueError, TypeError):
                    continue

                if not old_resolution.is_mapped:
                    continue

                if (
                    old_resolution.source.entity == source_entity
                    and old_resolution.target.entity == target_entity
                    and old_resolution.foreign_key.name
                        == next(
                            fk.name for fk in mappings
                            if fk.child_entity == (
                                source_entity
                                if relationship_type != RELATIONSHIP_TYPE_ONE_TO_MANY
                                else target_entity
                            )
                            and fk.parent_entity == (
                                target_entity
                                if relationship_type != RELATIONSHIP_TYPE_ONE_TO_MANY
                                else source_entity
                            )
                        )
                ):
                    old_matches.append(old)

            if len(old_matches) > 1:
                raise _SpecificationCsvConversionError(
                    "relationships",
                    number,
                    "type",
                    "multiple existing relationships match this declaration.",
                )

            if old_matches:
                old = old_matches[0]
                metadata = {
                    key: value for key, value in old.items()
                    if key not in {
                        "source", "target", "type",
                        "source_participation", "target_participation",
                    }
                }
                relationship = copy.deepcopy(metadata) | relationship

            result.append(relationship)

        return result
