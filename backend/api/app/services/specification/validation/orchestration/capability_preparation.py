"""
Capability Specification Preparation

Author:
-------
Ranjoy Sen

Purpose:
--------
Prepare a safe specification for deterministic capability analysis.

Responsibilities:
-----------------
- Normalize entity and field structures for capability analysis.
- Normalize identity definitions and generation parameters.
- Retain structurally usable foreign-key endpoints.
- Neutralize population settings during capability validation.
"""

from typing import Any

from app.models.population_scaling_model import PopulationScaling


def build_capability_specification(specification):
    safe_entities: list[dict[str, Any]] = []

    safe_entity_names: set[str] = set()

    for entity in specification.get("entities", []):
                if not isinstance(entity, dict):
                    continue
                name = entity.get("name")
                if not isinstance(name, str) or not name.strip():
                    continue
                fields = entity.get("fields", [])
                if not isinstance(fields, list):
                    fields = []
                safe_fields = []
                for field_spec in fields:
                    if not isinstance(field_spec, dict):
                        continue
                    field_name = field_spec.get("name")
                    if not isinstance(field_name, str) or not field_name.strip():
                        continue
                    normalized_field = dict(field_spec)
                    if not isinstance(normalized_field.get("identity"), dict):
                        normalized_field["identity"] = {}
                    if not isinstance(normalized_field.get("generation"), dict):
                        normalized_field["generation"] = {}
                    generation = normalized_field["generation"]
                    if not isinstance(generation.get("parameters"), dict):
                        generation["parameters"] = {}
                    safe_fields.append(normalized_field)

                identity = entity.get("identity")
                if not isinstance(identity, dict):
                    identity = {"fields": []}
                else:
                    identity_fields = identity.get("fields", [])
                    if not isinstance(identity_fields, list):
                        identity_fields = []
                    identity = {
                        **identity,
                        "fields": [
                            item for item in identity_fields
                            if isinstance(item, str) and item.strip()
                        ],
                    }

                safe_entities.append({
                    **entity,
                    "name": name.strip(),
                    "fields": safe_fields,
                    "identity": identity,
                    "population": {
                        "count": None,
                        "scaling": PopulationScaling.SCALABLE.value,
                    },
                })
                safe_entity_names.add(name.strip())

    safe_foreign_keys = []

    raw_foreign_keys = specification.get("foreign_keys", [])

    if isinstance(raw_foreign_keys, list):
                for foreign_key in raw_foreign_keys:
                    if not isinstance(foreign_key, dict):
                        continue
                    source = foreign_key.get("source")
                    target = foreign_key.get("target")
                    if not isinstance(source, dict) or not isinstance(target, dict):
                        continue
                    child = source.get("entity")
                    parent = target.get("entity")
                    child_fields = source.get("fields")
                    parent_fields = target.get("fields")
                    if (
                        not isinstance(child, str)
                        or not isinstance(parent, str)
                        or child.strip() not in safe_entity_names
                        or parent.strip() not in safe_entity_names
                        or not isinstance(child_fields, list)
                        or not isinstance(parent_fields, list)
                        or not child_fields
                        or len(child_fields) != len(parent_fields)
                        or not all(isinstance(item, str) and item.strip() for item in child_fields)
                        or not all(isinstance(item, str) and item.strip() for item in parent_fields)
                    ):
                        continue
                    safe_foreign_keys.append({
                        **foreign_key,
                        "source": {**source, "entity": child.strip()},
                        "target": {**target, "entity": parent.strip()},
                    })

    raw_relationships = specification.get("relationships", [])

    safe_relationships = (
                raw_relationships if isinstance(raw_relationships, list) else []
            )

    capability_specification = {
                **specification,
                "entities": safe_entities,
                "foreign_keys": safe_foreign_keys,
                "relationships": safe_relationships,
            }
    return capability_specification
