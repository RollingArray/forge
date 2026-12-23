"""
File: generation_validation_status_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the canonical outcomes of generation validation.

Responsibilities:
-----------------
- Represent passed validation outcomes.
- Represent failed validation outcomes.
- Represent validation rules that were not evaluated.
"""

from enum import StrEnum


class GenerationValidationStatus(StrEnum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    NOT_EVALUATED = "NOT_EVALUATED"
