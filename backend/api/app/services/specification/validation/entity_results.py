"""
Entity Validation Results

Author:
-------
Ranjoy Sen

Purpose:
--------
Build per-entity validation summaries from validation findings.

Responsibilities:
-----------------
- Associate findings with their corresponding entities.
- Count errors, warnings, and unsupported findings.
- Determine each entity's validation status.
- Preserve the validation result structure.
"""

from typing import Any


def build_entity_results(entities: list[dict[str, Any]], findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results = []

    for entity in entities:
        name = entity.get("name", "Unnamed Entity")

        entity_findings = [
            finding
            for finding in findings
            if (
                finding.get("entity") == name
                or (
                    isinstance(finding.get("entity"), str)
                    and finding["entity"].split(".", 1)[0] == name
                )
            )
        ]

        errors = sum(
            finding["severity"] == "error"
            for finding in entity_findings
        )

        warnings = sum(
            finding["severity"] == "warning"
            for finding in entity_findings
        )

        unsupported = sum(
            finding["severity"] == "unsupported"
            for finding in entity_findings
        )

        results.append(
            {
                "name": name,
                "status": (
                    "error"
                    if errors > 0 or unsupported > 0
                    else "warning"
                    if warnings > 0
                    else "valid"
                ),
                "checks": len(entity_findings),
                "errors": errors,
                "warnings": warnings,
                "unsupported": unsupported,
            }
        )

    return results
