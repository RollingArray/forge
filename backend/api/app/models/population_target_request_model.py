"""Population Target Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the PopulationTargetRequest data model used by FORGE.

Responsibilities:
-----------------
- Declare typed model fields: target, driver.
- Implement model validation and behavior through: validate_target, validate_driver."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

class PopulationTargetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target: int = Field(ge=1)
    driver: str = Field(min_length=1)

    @field_validator("target", mode="before")
    @classmethod
    def validate_target(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("target must be an integer.")
        return value

    @field_validator("driver", mode="before")
    @classmethod
    def validate_driver(cls, value: object) -> object:
        if not isinstance(value, str):
            raise ValueError("driver must be a string.")
        return value.strip()
