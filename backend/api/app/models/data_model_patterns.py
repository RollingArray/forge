"""Data Model Patterns

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide shared validation patterns for FORGE data model API fields.

Responsibilities:
-----------------
- Centralize reusable patterns used by data model validation.
- Keep field-level validation expressions consistent across API models."""

DATA_MODEL_COLOR_PATTERN = r"^#[0-9A-Fa-f]{6}$"
DATA_MODEL_TAG_PATTERN = r"^\S(?:.*\S)?$"
