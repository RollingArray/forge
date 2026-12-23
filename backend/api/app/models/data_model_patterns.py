"""
File: data_model_patterns.py
Title: Data Model Validation Patterns

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide reusable regular expressions for FORGE data model field validation.

Responsibilities:
-----------------
- Define the accepted hexadecimal color format.
- Define the whitespace constraints for data model tags.
- Centralize validation patterns shared by API request models.
"""

DATA_MODEL_COLOR_PATTERN = r"^#[0-9A-Fa-f]{6}$"
DATA_MODEL_TAG_PATTERN = r"^\S(?:.*\S)?$"
