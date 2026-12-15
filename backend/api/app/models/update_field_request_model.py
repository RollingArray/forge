"""Update Field Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to update an existing FORGE field.

Responsibilities:
-----------------
- Declare typed model fields: name, type, identity, generation.
- Implement model validation and behavior through: validate_name."""

from __future__ import annotations

from app.constants.specification_vocabulary import Distribution, FieldType, GenerationStrategy, IdentityStrategy, StringCharacterSet, StringGenerator

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.field_generation_model_model import FieldGenerationModel

from app.models.field_identity_model_model import FieldIdentityModel

class UpdateFieldRequest(BaseModel):
    """Request to update an existing FORGE field."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1)
    type: FieldType | None = None
    identity: FieldIdentityModel | None = None
    generation: FieldGenerationModel | None = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: object) -> object:
        """Require a non-empty field name when a name is supplied."""

        if value is None:
            return value

        if not isinstance(value, str):
            raise ValueError("name must be a string.")

        value = value.strip()

        if not value:
            raise ValueError("name must not be empty.")

        return value
