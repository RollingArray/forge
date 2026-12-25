"""Ollama Whole Specification Normalization

Author:
-------
Ranjoy Sen

Purpose:
--------
Applies deterministic FORGE defaults and validates canonical specification structure.

Responsibilities:
-----------------
- Apply specification defaults to the proposed specification.
- Normalize the specification using its canonical version.
- Validate vocabulary and canonical structure.
- Return the normalized specification for proposal processing."""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes

from app.services.specification.defaults.service import apply_specification_defaults


def normalize_and_validate_specification(
    specification: dict,
    assumptions: list[str],
    canonical_version: str,
    vocabulary_version: str,
) -> tuple[dict, list[str]]:
    """Apply deterministic FORGE defaults and validate canonical structure."""

    # Apply established FORGE defaults deterministically.
    # Preserve explicitly supplied population values.
    specification, assumptions = apply_specification_defaults(
        specification,
        assumptions,
    )

    generation = specification.get("generation")
    if isinstance(generation, dict):
        if "seed" not in generation:
            generation["seed"] = 42
            assumption = (
                "FORGE default applied: generation.seed = 42; "
                "the user did not specify a seed."
            )
            if assumption not in assumptions:
                assumptions.append(assumption)

        if "scenario" not in generation:
            generation["scenario"] = "NORMAL"
            assumption = (
                "FORGE default applied: generation.scenario = NORMAL; "
                "the user did not specify a scenario."
            )
            if assumption not in assumptions:
                assumptions.append(assumption)

    # Enforce canonical field configuration for identifiers.
    # IDENTIFIER values use identity.strategy, never generation.strategy.
    entities = specification.get("entities")
    if isinstance(entities, list):
        for entity in entities:
            if not isinstance(entity, dict):
                continue

            fields = entity.get("fields")
            if not isinstance(fields, list):
                continue

            for field in fields:
                if (
                    not isinstance(field, dict)
                    or field.get("type") != specification_codes.FIELD_TYPE_IDENTIFIER
                ):
                    continue

                identity = field.get("identity")
                if not isinstance(identity, dict):
                    identity = {}
                    field["identity"] = identity

                identity["strategy"] = specification_codes.IDENTITY_STRATEGY_SEQUENTIAL_ID
                field.pop("generation", None)

    # Normalize unambiguous flat AI foreign-key shorthand.
    # Canonical validation remains strict.
    foreign_keys = specification.get("foreign_keys")
    if isinstance(foreign_keys, list):
        for foreign_key in foreign_keys:
            if not isinstance(foreign_key, dict):
                continue

            source_ref = foreign_key.get("source")
            target_ref = foreign_key.get("target")
            flat_fields = foreign_key.get("fields")

            if not (
                isinstance(source_ref, str)
                and isinstance(target_ref, str)
                and isinstance(flat_fields, list)
                and len(flat_fields) == 1
                and isinstance(flat_fields[0], str)
            ):
                continue

            if (
                source_ref.count(".") != 1
                or target_ref.count(".") != 1
            ):
                continue

            source_entity, source_field = source_ref.split(".", 1)
            target_entity, target_field = target_ref.split(".", 1)

            if not all((
                source_entity.strip(),
                source_field.strip(),
                target_entity.strip(),
                target_field.strip(),
            )):
                continue

            if not (
                source_field == target_field == flat_fields[0]
            ):
                continue

            foreign_key["source"] = {
                "entity": source_entity,
                "fields": [source_field],
            }
            foreign_key["target"] = {
                "entity": target_entity,
                "fields": [target_field],
            }
            foreign_key.pop("fields", None)

    required_keys = {
        "version",
        "vocabulary_version",
        "model",
        "generation",
        "entities",
        "relationships",
        "foreign_keys",
        "constraints",
        "dependencies",
        "statistical_behavior",
        "scenarios",
    }

    try:
        actual_keys = set(specification)
        if actual_keys != required_keys:
            missing = sorted(required_keys - actual_keys)
            unexpected = sorted(actual_keys - required_keys)
            details = []
            if missing:
                details.append(
                    "missing canonical keys: " + ", ".join(missing)
                )
            if unexpected:
                details.append(
                    "unexpected specification keys: "
                    + ", ".join(unexpected)
                )
            raise ValueError(
                "Specification has invalid canonical root keys ("
                + "; ".join(details)
                + ")."
            )

        if specification.get("version") != canonical_version:
            raise ValueError(
                "Specification has an unexpected canonical version."
            )
        if specification.get("vocabulary_version") != vocabulary_version:
            raise ValueError(
                "Specification has an unexpected vocabulary version."
            )
        if not isinstance(specification.get("model"), dict):
            raise ValueError("Specification has invalid model metadata.")
        if not isinstance(specification.get("generation"), dict):
            raise ValueError("Specification has invalid generation settings.")

        collection_keys = required_keys - {
            "version",
            "vocabulary_version",
            "model",
            "generation",
        }
        for key in collection_keys:
            if not isinstance(specification.get(key), list):
                raise ValueError(
                    f"Specification has an invalid '{key}' collection."
                )

        if not all(
            isinstance(item, dict)
            for key in collection_keys
            for item in specification[key]
        ):
            raise ValueError(
                "Specification contains a non-object collection item."
            )

        # Authoring returns a reviewable proposal. Generation
        # planning is performed only by the generation workflow;
        # its failures must not discard the proposed specification.
    except ValueError as exc:
        raise ValueError(
            "FORGE AI specification failed deterministic validation: "
            f"{exc}"
        ) from exc

    return specification, assumptions
