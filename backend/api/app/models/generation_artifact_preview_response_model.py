"""generation_artifact_preview_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the preview response for a generated CSV artifact.

Responsibilities:
-----------------
- Identify the generated entity and artifact filename.
- Return column names and preview rows.
- Expose total rows and the number of rows included in the preview."""

from typing import Any
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationArtifactPreviewResponse(BaseModel):
    """Preview of one generated CSV artifact."""

    entity_name: str
    filename: str
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    total_rows: int = Field(ge=0)
    preview_rows: int = Field(ge=0)
