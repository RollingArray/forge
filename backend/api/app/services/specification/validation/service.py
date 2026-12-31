"""
Specification Validation Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the stable facade for canonical specification validation.

Responsibilities:
-----------------
- Coordinate specification validation workflows.
- Delegate domain validation to focused modules.
- Preserve validation result structure and public interfaces.
- Aggregate validation findings and entity results.
"""

from typing import Any


from app.services.shared.validation.field_generation import validate_field_generation
from app.services.shared.relationships.endpoint import parse_relationship_endpoint
from app.services.population.constraint_analysis import (
    analyze_specification_constraints,
)


from .orchestration.input_normalization import normalize_validation_input
from .orchestration.entity_preparation import prepare_entity_validation
from .orchestration.metadata import validate_specification_metadata
from .orchestration.capability_preparation import build_capability_specification
from .orchestration.capability_diagnostics import add_capability_diagnostics
from .foreign_keys.validator import validate_foreign_keys
from .relationship_validation import validate_relationships
from .entity_validation import validate_entity
from .constraints_validation import validate_constraints
from .dependency_cycles import validate_dependency_cycles
from .entity_results import build_entity_results

class SpecificationValidationService:
    """Validate a canonical FORGE specification deterministically."""

    def validate(
        self,
        specification: dict[str, Any],
        *,
        allow_unmapped_relationship_warnings: bool = False,
    ) -> dict[str, Any]:
        findings: list[dict[str, Any]] = []
        sequence = 0

        def add(
            severity: str,
            category: str,
            title: str,
            details: str,
            entity: str | None = None,
            field: str | None = None,
            remediation: str | None = None,
        ) -> None:
            nonlocal sequence

            sequence += 1

            findings.append(
                {
                    "id": f"validation-{sequence}",
                    "severity": severity,
                    "category": category,
                    "title": title,
                    "details": details,
                    "entity": entity,
                    "field": field,
                    "remediation": remediation,
                }
            )

        specification, entities = normalize_validation_input(
            specification,
            add,
        )

        (
            entity_names,
            fields_by_entity,
            field_types_by_entity,
        ) = prepare_entity_validation(
            self,
            specification,
            entities,
            add,
        )

        model_name, version, vocabulary_version = (
            validate_specification_metadata(specification, add)
        )

        valid_foreign_key_names = self._validate_foreign_keys(
            specification=specification,
            entity_names=entity_names,
            fields_by_entity=fields_by_entity,
            add=add,
        )

        self._validate_relationships(
            specification=specification,
            entity_names=entity_names,
            fields_by_entity=fields_by_entity,
            valid_foreign_key_names=valid_foreign_key_names,
            allow_unmapped_relationship_warnings=(
                allow_unmapped_relationship_warnings
            ),
            add=add,
        )

        self._validate_constraints(
            specification=specification,
            entity_names=entity_names,
            fields_by_entity=fields_by_entity,
            field_types_by_entity=field_types_by_entity,
            add=add,
        )

        # Capability analysis is independent of structural validation.
        # Run it even when structural findings exist so users see all
        # specification issues in one validation pass.
        # Population settings are neutralized inside the capability pass.
        self._validate_capabilities(
            specification=specification,
            valid_foreign_key_names=valid_foreign_key_names,
            add=add,
        )

        errors = sum(
            finding["severity"] == "error"
            for finding in findings
        )

        warnings = sum(
            finding["severity"] == "warning"
            for finding in findings
        )

        passed = sum(
            finding["severity"] == "passed"
            for finding in findings
        )

        unsupported = sum(
            finding["severity"] == "unsupported"
            for finding in findings
        )

        return {
            "model_name": model_name or "Untitled Model",
            "specification_version": version or "Unknown",
            "vocabulary_version": vocabulary_version or "Unknown",
            "errors": errors,
            "warnings": warnings,
            "unsupported": unsupported,
            "passed": passed,
            "total_checks": len(findings),
            "entities_validated": len(entities),
            "can_continue": errors == 0 and unsupported == 0,
            "findings": findings,
            "entities": self._build_entity_results(
                entities,
                findings,
            ),
        }

    def _validate_capabilities(
        self,
        specification: dict[str, Any],
        valid_foreign_key_names: set[str],
        add,
    ) -> None:
        """Validate identity and relationship capabilities without populations."""
        capability_specification = build_capability_specification(specification)

        try:
            analysis = analyze_specification_constraints(capability_specification)
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            add(
                "error",
                "Specification",
                "Capability validation could not complete",
                (
                    "FORGE could not complete identity and relationship "
                    f"capability validation: {exc}"
                ),
                remediation=(
                    "Correct malformed identity, foreign-key, or relationship "
                    "definitions in Model Studio and validate again."
                ),
            )
            return

        add_capability_diagnostics(
            analysis=analysis,
            valid_foreign_key_names=valid_foreign_key_names,
            add=add,
        )

        self._validate_dependency_cycles(
            specification=capability_specification,
            add=add,
        )

    def _validate_dependency_cycles(
        self,
        specification: dict[str, Any],
        add,
    ) -> None:
        validate_dependency_cycles(specification, add)


    def _validate_entity(
        self,
        entity: dict[str, Any],
        entity_names: set[str],
        fields_by_entity: dict[str, set[str]],
        add,
    ) -> None:
        """Validate one canonical entity definition."""
        validate_entity(
            entity=entity,
            entity_names=entity_names,
            fields_by_entity=fields_by_entity,
            add=add,
        )

    def _validate_relationships(
        self,
        specification: dict[str, Any],
        entity_names: set[str],
        fields_by_entity: dict[str, set[str]],
        valid_foreign_key_names: set[str],
        add,
        allow_unmapped_relationship_warnings: bool = False,
    ) -> None:
        """Validate canonical structured relationship endpoints."""
        validate_relationships(
            specification=specification,
            entity_names=entity_names,
            fields_by_entity=fields_by_entity,
            valid_foreign_key_names=valid_foreign_key_names,
            allow_unmapped_relationship_warnings=(
                allow_unmapped_relationship_warnings
            ),
            add=add,
        )


    def _validate_foreign_keys(
        self,
        specification: dict[str, Any],
        entity_names: set[str],
        fields_by_entity: dict[str, set[str]],
        add,
    ) -> set[str]:
        """Validate foreign keys and return valid declaration names."""
        return validate_foreign_keys(
            specification=specification,
            entity_names=entity_names,
            fields_by_entity=fields_by_entity,
            add=add,
        )

    def _validate_constraints(
        self,
        specification: dict[str, Any],
        entity_names: set[str],
        fields_by_entity: dict[str, set[str]],
        field_types_by_entity: dict[str, dict[str, str]],
        add,
    ) -> None:
        validate_constraints(
            specification,
            entity_names,
            fields_by_entity,
            field_types_by_entity,
            add,
        )

    @staticmethod
    def _validate_reference(
        reference: str,
        entity_names: set[str],
        fields_by_entity: dict[str, set[str]],
    ) -> bool:
        if "." not in reference:
            return False

        entity, field = reference.split(".", 1)

        return (
            entity in entity_names
            and field in fields_by_entity.get(entity, set())
        )

    @staticmethod
    def _build_entity_results(entities: list[dict[str, Any]], findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return build_entity_results(entities, findings)
