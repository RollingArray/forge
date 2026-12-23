"""
File: population_target_request_model.py
Title: Population Target Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define and validate the requested target population for a generation operation.

Responsibilities:
-----------------
- Carry a positive target population count.
- Identify the entity or population driver.
- Reject boolean values supplied as population counts.
- Validate and normalize the driver as a non-empty string.
"""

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
