"""File: quality_identity.py
Generation Quality Implementation

Author:
-------
Ranjoy Sen

Purpose:
--------
Measure identity-space utilization.

Responsibilities:
-----------------
- Estimate available field-domain sizes.
- Evaluate identity-space utilization.
- Analyze generated identity characteristics.
"""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes
import logging
from collections import Counter
from typing import Any, Callable

from app.constants.specification_vocabulary import (
    INTEGER_DISTRIBUTIONS,
    RELATIONSHIP_TYPE_MANY_TO_MANY,
)
from app.models.relationship_resolution_status_model import RelationshipResolutionStatus
from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.planning.planner import GenerationPlan


class QualityIdentityMixin:
    @staticmethod
    def _field_domain_size(
        field: dict[str, Any],
    ) -> int | None:
        """Return a directly declared finite domain size."""

        generation = field.get("generation") or {}
        parameters = generation.get("parameters") or {}
        distribution = generation.get("distribution")

        values = parameters.get("values")

        if distribution == specification_codes.DISTRIBUTION_CATEGORICAL and isinstance(values, list):
            return len(values)

        if (
            field.get("type") == specification_codes.FIELD_TYPE_INTEGER
            and distribution in INTEGER_DISTRIBUTIONS
        ):
            minimum = parameters.get("minimum")
            maximum = parameters.get("maximum")

            if (
                isinstance(minimum, int)
                and isinstance(maximum, int)
                and maximum >= minimum
            ):
                return maximum - minimum + 1

        return None
    def analyze_identity_space_utilization(
        self,
        *,
        specification: dict[str, Any],
        plan: GenerationPlan,
        data_model_id: str,
        job_id: str,
    ) -> dict[str, Any]:
        """Measure identity-space utilization where capacity is determinable."""

        entity_map = {
            entity.get("name"): entity
            for entity in specification.get("entities", [])
        }

        group_by_child: dict[str, list[Any]] = {}

        for group in plan.relationship_groups:
            relationship_type = group.relationship_type.upper()

            # Only canonical FK mappings establish a parent-key-backed
            # identity dimension for the actual FK child entity.
            if (
                group.resolution_status != RelationshipResolutionStatus.MAPPED
                or relationship_type == RELATIONSHIP_TYPE_MANY_TO_MANY
            ):
                continue

            group_by_child.setdefault(
                group.child_entity,
                [],
            ).append(group)

        entities: dict[str, Any] = {}

        for entity in specification.get("entities", []):
            entity_name = entity.get("name")

            identity_fields = tuple(
                entity.get("identity", {}).get("fields", [])
            )

            if not identity_fields:
                continue

            identity_field_set = set(identity_fields)

            identities: set[tuple[Any, ...]] = set()

            for row in self._artifact_reader.iter_entity_chunks(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
            ):
                identities.add(
                    tuple(
                        row[field]
                        for field in identity_fields
                    )
                )

            generated_unique_identities = len(identities)

            field_map = {
                field.get("name"): field
                for field in entity.get("fields", [])
            }

            dimensions: list[int] = []
            dimension_sources: list[str] = []
            parent_backed_fields: set[str] = set()
            determinable = True

            for group in group_by_child.get(entity_name, []):
                child_fields = tuple(group.child_fields)

                if not child_fields:
                    continue

                if not all(
                    field in identity_field_set
                    for field in child_fields
                ):
                    continue

                if parent_backed_fields.intersection(child_fields):
                    continue

                parent_entity = entity_map.get(group.parent_entity)

                if parent_entity is None:
                    determinable = False
                    break

                parent_keys: set[tuple[str, ...]] = set()

                for row in self._artifact_reader.iter_entity_chunks(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    entity_name=group.parent_entity,
                ):
                    parent_keys.add(
                        tuple(
                            row[field]
                            for field in group.parent_fields
                        )
                    )

                if not parent_keys:
                    determinable = False
                    break

                dimensions.append(len(parent_keys))
                dimension_sources.append(
                    "parent:"
                    f"{group.parent_entity}"
                    f"{group.parent_fields}"
                )
                parent_backed_fields.update(child_fields)

            if not determinable:
                entities[entity_name] = {
                    "identity_fields": list(identity_fields),
                    "capacity_determinable": False,
                    "generated_unique_identities": generated_unique_identities,
                }
                continue

            for field_name in identity_fields:
                if field_name in parent_backed_fields:
                    continue

                field = field_map.get(field_name)

                if field is None:
                    determinable = False
                    break

                domain_size = self._field_domain_size(field)

                if domain_size is None:
                    determinable = False
                    break

                dimensions.append(domain_size)
                dimension_sources.append(f"field:{field_name}")

            if not determinable or not dimensions:
                entities[entity_name] = {
                    "identity_fields": list(identity_fields),
                    "capacity_determinable": False,
                    "generated_unique_identities": generated_unique_identities,
                }
                continue

            capacity = 1
            for dimension in dimensions:
                capacity *= dimension

            entities[entity_name] = {
                "identity_fields": list(identity_fields),
                "capacity_determinable": True,
                "dimension_sizes": dimensions,
                "dimension_sources": dimension_sources,
                "identity_space_capacity": capacity,
                "generated_unique_identities": generated_unique_identities,
                "utilization_rate": (
                    len(identities) / capacity
                    if capacity
                    else 0.0
                ),
            }

        return {
            "entities_analyzed": len(entities),
            "entities": entities,
        }
