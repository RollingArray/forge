"""create_data_model_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for creating a FORGE data model.

Responsibilities:
-----------------
- Validate the data model name and description.
- Validate the configured model color format.
- Represent the optional tags supplied during creation."""

from app.models.data_model_patterns import DATA_MODEL_COLOR_PATTERN
"""Dedicated model definition: CreateDataModelRequestModel."""

from pydantic import BaseModel, Field

class CreateDataModelRequestModel(BaseModel):
    """Request to create a FORGE data model."""

    name: str = Field(
        min_length=1,
        max_length=120,
    )

    description: str = Field(
        default="",
        max_length=500,
    )

    color: str = Field(
        pattern=DATA_MODEL_COLOR_PATTERN,
    )

    tags: list[str] = Field(
        default_factory=list,
        max_length=20,
    )
