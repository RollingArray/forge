"""
File: generation_validation_result.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the result contract returned by generation validation.

Responsibilities:
-----------------
- Represent the overall validation outcome.
- Expose validation counts, errors, warnings and evidence.
"""

from dataclasses import dataclass, field

from app.interfaces.validation_evidence import ValidationEvidence


@dataclass
class GenerationValidationResult:
    valid: bool
    entity_count: int
    generated_rows: int
    expected_rows: int
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    evidence: ValidationEvidence = field(
        default_factory=ValidationEvidence,
    )

    @property
    def error_count(self) -> int:
        return len(self.errors)
