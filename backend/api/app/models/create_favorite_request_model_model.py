"""Create Favorite Request Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to favorite a data model or generation execution.

Responsibilities:
-----------------
- Declare typed model fields: resource_type, data_model_id, job_id, entity_name.
- Implement model validation and behavior through: validate_resource_reference."""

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
