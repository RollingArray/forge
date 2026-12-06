"""
FORGE Advanced Pattern Generation preview API models.
"""

from pydantic import BaseModel, ConfigDict, Field


class PatternPreviewRequestModel(BaseModel):
    """Request to generate deterministic APG preview values."""

    model_config = ConfigDict(extra="forbid")

    pattern: str = Field(min_length=1, max_length=512)
    sample_count: int = Field(default=3, ge=1, le=5)


class PatternPreviewResponseModel(BaseModel):
    """Generated preview values for an APG expression."""

    valid: bool = True
    preview_values: list[str] = Field(default_factory=list)
