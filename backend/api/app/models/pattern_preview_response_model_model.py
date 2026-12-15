"""Pattern Preview Response Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Generated preview values for an APG expression.

Responsibilities:
-----------------
- Declare typed model fields: valid, preview_values.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from pydantic import BaseModel, ConfigDict, Field

class PatternPreviewResponseModel(BaseModel):
    """Generated preview values for an APG expression."""

    valid: bool = True
    preview_values: list[str] = Field(default_factory=list)
