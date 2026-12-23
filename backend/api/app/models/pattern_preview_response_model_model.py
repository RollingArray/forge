"""
File: pattern_preview_response_model_model.py
Title: Pattern Preview Response Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent the validation result and sample values from an APG pattern preview.

Responsibilities:
-----------------
- Report whether the pattern preview is valid.
- Return the generated preview values.
- Default the preview value collection to an empty list.
"""

from pydantic import BaseModel, ConfigDict, Field

class PatternPreviewResponseModel(BaseModel):
    """Generated preview values for an APG expression."""

    valid: bool = True
    preview_values: list[str] = Field(default_factory=list)
