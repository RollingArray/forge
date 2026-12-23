"""
File: create_favorite_request_model_model.py
Title: Create Favorite Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the request contract for favoriting FORGE resources.

Responsibilities:
-----------------
- Identify the favorite resource type and associated data model.
- Carry optional job and generated entity references.
- Require job identifiers for job-specific resource types.
- Require entity names for generated-table favorites.
- Reject references that do not match the selected resource type.
"""

from pydantic import BaseModel, ConfigDict, model_validator

from app.interfaces.favorite import FavoriteResourceType, JOB_RESOURCE_TYPES

class CreateFavoriteRequestModel(BaseModel):
    """Request to favorite a data model or generation execution."""

    model_config = ConfigDict(extra="forbid")

    resource_type: FavoriteResourceType
    data_model_id: str
    job_id: str | None = None
    entity_name: str | None = None

    @model_validator(mode="after")
    def validate_resource_reference(self):
        if not self.data_model_id.strip():
            raise ValueError("data_model_id must not be empty.")

        if self.resource_type in JOB_RESOURCE_TYPES:
            if self.job_id is None or not self.job_id.strip():
                raise ValueError("job_id is required for this resource type.")
        elif self.job_id is not None:
            raise ValueError("job_id is only valid for job-specific resources.")

        if self.resource_type == FavoriteResourceType.GENERATED_TABLE:
            if self.entity_name is None or not self.entity_name.strip():
                raise ValueError("entity_name is required for generated tables.")
        elif self.entity_name is not None:
            raise ValueError("entity_name is only valid for generated tables.")

        return self
