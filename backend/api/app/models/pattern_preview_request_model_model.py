"""
File: pattern_preview_request_model_model.py
Title: Pattern Preview Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the request contract for generating deterministic APG pattern previews.

Responsibilities:
-----------------
- Carry the pattern expression to preview.
- Configure the requested sample count.
- Constrain the sample count to the supported range of one to five.
- Reject unexpected request properties.
"""

from pydantic import BaseModel, ConfigDict, Field

class PatternPreviewRequestModel(BaseModel):
    """Request to generate deterministic APG preview values."""

    model_config = ConfigDict(extra="forbid")

    pattern: str = Field(min_length=1, max_length=512)
    sample_count: int = Field(default=3, ge=1, le=5)
