"""Pattern Preview Request Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to generate deterministic APG preview values.

Responsibilities:
-----------------
- Declare typed model fields: pattern, sample_count.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from pydantic import BaseModel, ConfigDict, Field

class PatternPreviewRequestModel(BaseModel):
    """Request to generate deterministic APG preview values."""

    model_config = ConfigDict(extra="forbid")

    pattern: str = Field(min_length=1, max_length=512)
    sample_count: int = Field(default=3, ge=1, le=5)
