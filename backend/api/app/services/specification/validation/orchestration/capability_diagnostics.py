"""
Capability Diagnostic Translation

Author:
-------
Ranjoy Sen

Purpose:
--------
Translate capability analysis results into canonical validation findings.

Responsibilities:
-----------------
- Suppress diagnostics owned by structural validators and the planner.
- Map capability diagnostics to canonical categories and severity.
- Preserve remediation messages and entity or field attribution.
- Report complete ordered relationship mappings as passed findings.
"""

from app.models.relationship_resolution_status_model import RelationshipResolutionStatus


def add_capability_diagnostics(analysis, valid_foreign_key_names, add):
    structural_diagnostics_owned_by_validator = {
                # Entity structure is authoritatively checked by _validate_entity.
                "INVALID_ENTITIES",
                "EMPTY_ENTITIES",
                "INVALID_ENTITY",
                "DUPLICATE_ENTITY",
                # Foreign-key structure is authoritatively checked by
                # _validate_foreign_keys.
                "INVALID_FOREIGN_KEYS",
                "INVALID_FOREIGN_KEY",
                "INVALID_FOREIGN_KEY_ENDPOINT",
                "INVALID_FOREIGN_KEY_MAPPING",
                "SELF_REFERENCING_FOREIGN_KEY",
                "DUPLICATE_FOREIGN_KEY_FIELD",
                "FOREIGN_KEY_FIELD_MISSING",
                "FOREIGN_KEY_PARENT_IDENTITY_MISSING",
                "FOREIGN_KEY_TARGET_IDENTITY_MISMATCH",
                # Relationship declaration structure is checked by
                # _validate_relationships.
                "INVALID_RELATIONSHIPS",
                "INVALID_RELATIONSHIP",
                "INVALID_RELATIONSHIP_ENDPOINT",
                "INVALID_RELATIONSHIP_PARTICIPATION",
                "UNSUPPORTED_RELATIONSHIP_TYPE",
                "UNKNOWN_RELATIONSHIP_ENTITY",
                "UNKNOWN_RELATIONSHIP_FIELD",
                # Identity field structure is checked by _validate_entity.
                "INVALID_IDENTITY_FIELDS",
                "IDENTITY_FIELD_MISSING",
            }

    population_diagnostics_owned_by_planner = {
                "INVALID_POPULATION_COUNT",
                "UNSUPPORTED_SCALING",
                "FIXED_COUNT_MISSING",
            }

    suppressed_diagnostics = (
                structural_diagnostics_owned_by_validator
                | population_diagnostics_owned_by_planner
            )

    for diagnostic in analysis.diagnostics:
                code = diagnostic.get("code", "CAPABILITY_VALIDATION")
                if code in suppressed_diagnostics:
                    continue

                message = diagnostic.get("message", "Capability check failed.")
                subject = diagnostic.get("subject", "")
                is_relationship = (
                    "RELATIONSHIP" in code
                    or code == "UNSUPPORTED_MANY_TO_MANY"
                )
                is_unsupported = (
                    code == "UNSUPPORTED_LOCAL_IDENTITY"
                    or code == "UNSUPPORTED_MANY_TO_MANY"
                )

                if code == "UNSUPPORTED_LOCAL_IDENTITY":
                    category = "Generation"
                    remediation = (
                        "Choose an identity configuration supported by FORGE, "
                        "such as a sequential identifier or a supported finite "
                        "identity domain."
                    )
                elif is_relationship:
                    category = "Relationship"
                    remediation = (
                        "Correct the relationship endpoints and cardinality, or "
                        "add one complete ordered foreign-key mapping in the "
                        "direction required by the declared relationship."
                        if not is_unsupported
                        else "Model the association explicitly using supported "
                        "junction-entity and foreign-key definitions."
                    )
                else:
                    category = "Entity" if "IDENTITY" in code else "Foreign Key"
                    remediation = (
                        "Correct the identity or foreign-key definition in "
                        "Model Studio and validate the specification again."
                    )

                entity = None
                field = None
                if category == "Generation" and isinstance(subject, str) and "." in subject:
                    entity, field = subject.split(".", 1)
                elif category == "Entity":
                    entity = subject or None

                severity = "unsupported" if is_unsupported else "error"
                add(
                    severity,
                    category,
                    code.replace("_", " ").title(),
                    message,
                    entity,
                    field,
                    remediation,
                )

    seen_mapped: set[tuple[str, str, str, str]] = set()

    for relationship in analysis.relationships:
                if (
                    relationship.status != RelationshipResolutionStatus.MAPPED
                    or not relationship.fk_name
                    or relationship.fk_name not in valid_foreign_key_names
                ):
                    continue
                key = (
                    relationship.source,
                    relationship.target,
                    relationship.relationship_type,
                    relationship.fk_name,
                )
                if key in seen_mapped:
                    continue
                seen_mapped.add(key)
                add(
                    "passed",
                    "Relationship",
                    "Relationship mapping is valid",
                    (
                        f"{relationship.source} → {relationship.target} is mapped "
                        f"through {relationship.fk_name} ({relationship.fk_direction}). "
                        f"Child entity: {relationship.child_entity}; parent entity: "
                        f"{relationship.parent_entity}. Endpoint fields match in "
                        "the declared order. Row-level cardinality and participation "
                        "remain subject to generation-time verification."
                    ),
                    relationship.child_entity,
                )
