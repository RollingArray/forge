"""
File: validation_evidence.py
Title: Validation Evidence Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the structured evidence produced during generation validation.

Responsibilities:
-----------------
- Represent evidence across validation categories.
- Preserve machine-readable validation evidence.
- Capture completeness, schema and key validation results.
- Represent domain validity, coverage and rule outcomes.
- Serialize collected evidence into a dictionary.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ValidationEvidence:
    """Measured evidence collected during production dataset validation."""

    completeness: dict[str, Any] = field(default_factory=dict)
    schema: dict[str, Any] = field(default_factory=dict)
    primary_keys: dict[str, Any] = field(default_factory=dict)
    foreign_keys: dict[str, Any] = field(default_factory=dict)
    constraints: dict[str, Any] = field(default_factory=dict)
    domain_validity: dict[str, Any] = field(default_factory=dict)
    null_completeness: dict[str, Any] = field(default_factory=dict)
    conversion_errors: list[dict[str, Any]] = field(default_factory=list)
    coverage: dict[str, Any] = field(default_factory=dict)
    rule_results: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return machine-readable validation evidence."""

        return {
            "completeness": self.completeness,
            "schema": self.schema,
            "primary_keys": self.primary_keys,
            "foreign_keys": self.foreign_keys,
            "constraints": self.constraints,
            "domain_validity": self.domain_validity,
            "null_completeness": self.null_completeness,
            "conversion_errors": self.conversion_errors,
            "coverage": self.coverage,
            "rule_results": self.rule_results,
        }
