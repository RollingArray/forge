"""
File: coverage.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Builds validation coverage evidence.

Responsibilities:
-----------------
- Count declared and checked entities.
- Report relationship and constraint coverage.
- Report domain and null-completeness coverage.
"""
from __future__ import annotations

from typing import Any


def build_coverage_evidence(
    *,
    entities: list[dict[str, Any]],
    foreign_keys: list[Any],
    specification: dict[str, Any],
    evidence: Any,
) -> dict[str, Any]:
    coverage = {
        "entities_declared": len(entities),
        "entities_population_checked": (
            evidence.completeness.get("entities_checked", 0)
        ),
        "entities_schema_checked": (
            evidence.schema.get("entities_checked", 0)
        ),
        "entities_identity_checked": (
            evidence.primary_keys.get("entities_checked", 0)
        ),
        "relationships_declared": len(foreign_keys),
        "relationships_checked": (
            evidence.foreign_keys.get(
                "relationships_checked",
                0,
            )
        ),
        "constraints_declared": len(
            specification.get("constraints", [])
        ),
        "constraints_checked": (
            evidence.constraints.get(
                "constraints_checked",
                0,
            )
        ),
        "domain_fields_checked": (
            evidence.domain_validity.get(
                "fields_checked",
                0,
            )
        ),
        "null_fields_checked": (
            evidence.null_completeness.get(
                "fields_checked",
                0,
            )
        ),
    }

    return coverage
