"""generation_artifact_page_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines a bounded page of rows from a generated CSV artifact.

Responsibilities:
-----------------
- Identify the generated entity and artifact filename.
- Return column names and the requested page of rows.
- Expose total row count, pagination, and search information."""

from typing import Any
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationArtifactPageResponse(BaseModel):
    """One bounded page of rows from a generated CSV artifact."""

    entity_name: str
    filename: str
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    total_rows: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)
    search: str = ""
