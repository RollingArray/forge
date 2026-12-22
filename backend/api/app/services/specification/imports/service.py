"""
Specification Import Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the public orchestration interface for importing Specification
Wizard CSV sections into FORGE specification structures.

Responsibilities:
-----------------
- Coordinate CSV parsing and section conversion.
- Delegate entity, field, and generation conversion to focused modules.
- Coordinate specification merge stages.
- Return merge results, conflicts, issues, and application readiness.
"""

from __future__ import annotations

from app.services.specification.imports.constants import (
    SpecificationImportConstants,
)
from app.services.specification.imports.helpers import ImportHelpersMixin
from app.services.specification.imports.entity_conversion import (
    ImportEntityConversionMixin,
)
from app.services.specification.imports.field_conversion import (
    ImportFieldConversionMixin,
)
from app.services.specification.imports.generation_conversion import (
    ImportGenerationConversionMixin,
)

import json
import math
from decimal import Decimal, InvalidOperation
from typing import Any, get_args

from app.constants.specification_vocabulary import (
    ConstraintOperator,
    Distribution,
    FieldType,
    GenerationStrategy,
    IdentityStrategy,
    RelationshipParticipation,
    RelationshipType,
    SemanticMode,
    StringCharacterSet,
    StringGenerator,
)
from app.models.specification_entity_model import PopulationScaling

from app.services.specification.csv.parser import SpecificationCsvParser


from app.services.specification.imports.merge import (
    MergeContext,
    merge_entities,
    initialize_identity_maps,
    merge_fields,
    finalize_identities,
    merge_foreign_keys,
    merge_relationships,
    merge_constraints,
)

class SpecificationImportService(
    ImportEntityConversionMixin,
    ImportFieldConversionMixin,
    ImportGenerationConversionMixin,
    ImportHelpersMixin,
    SpecificationImportConstants,
):
    """Parse and convert the five Specification Wizard CSV sections."""




    def __init__(
        self,
        csv_parser: SpecificationCsvParser | None = None,
    ) -> None:
        self._csv_parser = csv_parser or SpecificationCsvParser()

    def parse_and_convert(
        self,
        csv_sections: dict[str, str],
    ) -> dict[str, Any]:
        """Parse all sections and convert valid rows to FORGE structures."""

        parsed_sections: dict[str, Any] = {}
        converted_sections: dict[str, list[dict[str, Any]]] = {}
        issues: list[dict[str, Any]] = []

        for section, expected_headers in self.SECTION_HEADERS.items():
            parsed = self._csv_parser.parse_section(
                section=section,
                content=csv_sections.get(section, ""),
                expected_headers=expected_headers,
                required_headers=self.REQUIRED_HEADERS[section],
            )
            parsed_sections[section] = parsed
            for error in parsed["errors"]:
                issues.append({
                    "section": section,
                    "row": error.get("row"),
                    "column": error.get("column"),
                    "message": error["message"],
                })

        converted_sections["entities"] = self._convert_entities(
            parsed_sections["entities"], issues
        )
        converted_sections["fields_and_keys"] = self._convert_fields(
            parsed_sections["fields_and_keys"], issues
        )
        converted_sections["foreign_keys"] = self._convert_foreign_keys(
            parsed_sections["foreign_keys"], issues
        )
        converted_sections["relationships"] = self._convert_relationships(
            parsed_sections["relationships"], issues
        )
        converted_sections["constraints"] = self._convert_constraints(
            parsed_sections["constraints"], issues
        )

        return {
            "sections": parsed_sections,
            "converted": converted_sections,
            "issues": issues,
        }


















    def merge_into_specification(
        self,
        existing_specification: dict[str, Any],
        parsed_result: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Build an additions-only candidate without mutating the input.

        Exact existing definitions are no-ops. Definitions that reuse an
        existing natural key with different content are conflicts. Existing
        definitions not present in the import are always preserved.
        """

        from copy import deepcopy

        candidate = deepcopy(existing_specification)
        candidate.setdefault("entities", [])
        candidate.setdefault("foreign_keys", [])
        candidate.setdefault("relationships", [])
        candidate.setdefault("constraints", [])

        additions: list[dict[str, Any]] = []
        already_present: list[dict[str, Any]] = []
        conflicts: list[dict[str, Any]] = []
        issues: list[dict[str, Any]] = list(parsed_result.get("issues", []))

        converted = parsed_result.get("converted", {})

        # Track natural keys to catch duplicates within the submitted CSV.
        seen_entities: set[str] = set()
        seen_fields: set[tuple[str, str]] = set()
        seen_foreign_keys: set[str] = set()
        seen_relationships: set[tuple[tuple[str, tuple[str, ...]], tuple[str, tuple[str, ...]], str]] = set()
        seen_constraints: set[str] = set()

        # 1. Entities
        ctx = MergeContext(
            candidate=candidate,
            converted=converted,
            additions=additions,
            already_present=already_present,
            conflicts=conflicts,
            issues=issues,
            seen_entities=seen_entities,
            seen_fields=seen_fields,
            seen_foreign_keys=seen_foreign_keys,
            seen_relationships=seen_relationships,
            seen_constraints=seen_constraints,
        )

        merge_entities(self, ctx)

        # 2. Fields and ordered entity identities
        identity_positions: dict[str, dict[int, str]] = {}
        identity_members: dict[str, set[str]] = {}

        initialize_identity_maps(self, ctx)

        merge_fields(self, ctx)

        finalize_identities(self, ctx)

        # 3. Foreign keys. Target fields are derived from target identity.
        merge_foreign_keys(self, ctx)

        # 4. Relationships. Derive endpoints from exactly one FK.
        merge_relationships(self, ctx)

        # 5. Constraints. Convert the value using the referenced field type.
        merge_constraints(self, ctx)

        return {
            "candidate": candidate,
            "additions": additions,
            "already_present": already_present,
            "conflicts": conflicts,
            "issues": issues,
            "can_apply": not issues and not conflicts,
            "summary": {
                "additions": len(additions),
                "already_present": len(already_present),
                "conflicts": len(conflicts),
                "issues": len(issues),
            },
        }
