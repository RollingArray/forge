"""update_data_model_request_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for updating an existing FORGE data model.

Responsibilities:
-----------------
- Validate the updated data model name and description.
- Validate the configured model color format.
- Represent the tags supplied with the update."""

from app.models.data_model_patterns import DATA_MODEL_COLOR_PATTERN
"""Dedicated model definition: UpdateDataModelRequestModel."""

from pydantic import BaseModel, Field

class UpdateDataModelRequestModel(BaseModel):
    """Request to update a FORGE data model."""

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
