"""
specification_csv_replacement_service.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the public CSV replacement conversion service.

Responsibilities:
-----------------
- Initialize CSV parser and export header definitions.
- Validate and dispatch replacement CSV sections.
- Coordinate entity, field, key, relationship, and constraint conversion.
- Return converted replacement sections and validation issues.
"""

from __future__ import annotations

import copy
import json
from typing import Any
from app.services.specification.csv.export_service import (
    SpecificationCsvExportService,
)
from app.services.specification.csv.parser import SpecificationCsvParser
from app.services.shared.relationships.endpoint import (
    normalize_foreign_key_mappings,
    resolve_relationship_mapping,
)

from app.services.specification.csv.replacement.errors import _SpecificationCsvConversionError
from app.services.specification.csv.replacement.constants import SpecificationCsvReplacementConstants
from app.services.specification.csv.replacement.entity import ReplacementEntityMixin
from app.services.specification.csv.replacement.field import ReplacementFieldMixin
from app.services.specification.csv.replacement.generation import ReplacementGenerationMixin
from app.services.specification.csv.replacement.foreign_key import ReplacementForeignKeyMixin
from app.services.specification.csv.replacement.relationship import ReplacementRelationshipMixin
from app.services.specification.csv.replacement.constraint import ReplacementConstraintMixin
from app.services.specification.csv.replacement.helpers import ReplacementHelpersMixin


class SpecificationCsvReplacementService(ReplacementEntityMixin, ReplacementFieldMixin, ReplacementGenerationMixin, ReplacementForeignKeyMixin, ReplacementRelationshipMixin, ReplacementConstraintMixin, ReplacementHelpersMixin, SpecificationCsvReplacementConstants):
    """Convert edited wizard CSV sections into a canonical specification.

        Unlike the additive importer, this service treats the five CSV sections
        as the complete desired state. Rows omitted from a section are deleted.

        Existing metadata that is not represented in CSV is retained for matching
        entities and fields. Top-level sections outside the five CSV sections are
        preserved unchanged.
        """

    def __init__(self, csv_parser: SpecificationCsvParser | None = None):
        self._parser = csv_parser or SpecificationCsvParser()
        self._headers = SpecificationCsvExportService.SECTION_HEADERS

    def convert(
        self,
        csv_sections: dict[str, str],
        existing_specification: dict[str, Any],
    ) -> dict[str, Any]:
        """Return a candidate specification and structured conversion issues."""
        if not isinstance(existing_specification, dict):
            raise ValueError("Existing specification must be a JSON object.")

        parsed: dict[str, Any] = {}
        issues: list[dict[str, Any]] = []

        for section in self.SECTIONS:
            content = csv_sections.get(section, "")
            if not isinstance(content, str) or not content.strip():
                issues.append({
                    "section": section,
                    "row": None,
                    "column": None,
                    "message": (
                        "This replacement section is required and must "
                        "include its CSV header, even when it has no rows."
                    ),
                })
                continue

            result = self._parser.parse_section(
                section=section,
                content=content,
                expected_headers=self._headers[section],
                required_headers=self.REQUIRED_HEADERS[section],
            )
            parsed[section] = result
            for error in result.get("errors", []):
                issues.append({
                    "section": section,
                    "row": error.get("row"),
                    "column": error.get("column"),
                    "message": error.get("message", "Invalid CSV input."),
                })

        if issues:
            return {"specification": None, "issues": issues}

        candidate = copy.deepcopy(existing_specification)

        try:
            entities, entity_lookup = self._convert_entities(
                parsed["entities"], existing_specification
            )
            self._convert_fields(
                parsed["fields_and_keys"],
                entities,
                entity_lookup,
                existing_specification,
            )
            candidate["entities"] = entities
            candidate["foreign_keys"] = self._convert_foreign_keys(
                parsed["foreign_keys"],
                entities,
                existing_specification.get("foreign_keys", []),
            )
            candidate["relationships"] = self._convert_relationships(
                parsed["relationships"],
                candidate["foreign_keys"],
                existing_specification.get("relationships", []),
            )
            candidate["constraints"] = self._convert_constraints(
                parsed["constraints"],
                existing_specification.get("constraints", []),
                entities,
            )
        except _SpecificationCsvConversionError as exc:
            issues.append({
                "section": exc.section,
                "row": exc.row,
                "column": exc.column,
                "message": str(exc),
            })
            return {"specification": None, "issues": issues}
        except ValueError as exc:
            issues.append({
                "section": "fields_and_keys",
                "row": None,
                "column": None,
                "message": str(exc),
            })
            return {"specification": None, "issues": issues}

        return {"specification": candidate, "issues": []}
