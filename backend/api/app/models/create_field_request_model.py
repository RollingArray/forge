"""
File: create_field_request_model.py
Title: Create Field Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define and validate a request to add a field to a FORGE entity.

Responsibilities:
-----------------
- Represent the field name and specification field type.
- Carry optional identity and generation configurations.
- Normalize the field name before validation.
- Reject non-string and whitespace-only field names.
"""

from __future__ import annotations

from app.constants.specification_vocabulary import Distribution, FieldType, GenerationStrategy, IdentityStrategy, StringCharacterSet, StringGenerator

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.field_generation_model_model import FieldGenerationModel

from app.models.field_identity_model_model import FieldIdentityModel

class CreateFieldRequest(BaseModel):
    """Request to add a field to a FORGE entity."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    type: FieldType
    identity: FieldIdentityModel | None = None
    generation: FieldGenerationModel | None = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: object) -> object:
        """Require a non-empty field name after trimming whitespace."""

        if not isinstance(value, str):
            raise ValueError("name must be a string.")

        value = value.strip()

        if not value:
            raise ValueError("name must not be empty.")

        return value
