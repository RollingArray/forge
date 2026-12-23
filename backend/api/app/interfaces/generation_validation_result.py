"""
File: generation_validation_result.py
Title: Generation Validation Result

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the result contract returned by FORGE generation validation.

Responsibilities:
-----------------
- Represent the overall generation validation outcome.
- Expose entity and generated-row counts.
- Collect validation errors and warnings.
- Provide structured validation evidence.
- Expose derived validation error counts.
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
