"""
specification_csv_replacement_constants.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Centralize CSV replacement section and column definitions.

Responsibilities:
-----------------
- Define supported replacement CSV sections.
- Define required headers for each section.
- Map generation parameter columns to specification fields.
"""

from __future__ import annotations

class SpecificationCsvReplacementConstants:
        SECTIONS = (
            "entities",
            "fields_and_keys",
            "foreign_keys",
            "relationships",
            "constraints",
        )
        REQUIRED_HEADERS = {
            "entities": ("entity",),
            "fields_and_keys": ("entity", "field", "type"),
            "foreign_keys": (
                "source_entity", "source_fields", "target_entity",
            ),
            "relationships": (
                "source_entity",
                "target_entity",
                "type",
                "source_participation",
                "target_participation",
            ),
            "constraints": (
                "entity", "field", "operator", "value",
            ),
        }
        PARAMETER_COLUMNS = {
            "minimum": "minimum",
            "maximum": "maximum",
            "minimum_length": "minimum_length",
            "maximum_length": "maximum_length",
            "character_set": "character_set",
            "pattern": "pattern",
            "values": "values",
            "weights": "weights",
            "semantic_description": "description",
            "semantic_mode": "mode",
        }
