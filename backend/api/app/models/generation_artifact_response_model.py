"""generation_artifact_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the API representation of a generated CSV artifact.

Responsibilities:
-----------------
- Identify the generated entity and artifact filename.
- Expose the artifact's row count.
- Report the artifact's size in bytes."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationArtifactResponse(BaseModel):
    """One generated CSV artifact."""

    entity_name: str
    filename: str
    rows: int = Field(ge=0)
    size_bytes: int = Field(ge=0)
