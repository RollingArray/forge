"""Create Foreign Key Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to create a deterministic FORGE foreign key.

Responsibilities:
-----------------
- Declare typed model fields: source_entity, source_fields, target_entity.
- Implement model validation and behavior through: validate_entity_name, validate_source_fields."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

class CreateForeignKeyRequest(BaseModel):
    """Request to create a deterministic FORGE foreign key."""

    model_config = ConfigDict(extra="forbid")

    source_entity: str = Field(min_length=1)
    source_fields: list[str] = Field(min_length=1)
    target_entity: str = Field(min_length=1)

    @field_validator("source_entity", "target_entity")
    @classmethod
    def validate_entity_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Entity name must not be empty.")

        return value

    @field_validator("source_fields")
    @classmethod
    def validate_source_fields(
        cls,
        value: list[str],
    ) -> list[str]:
        normalized = []

        for field_name in value:
            if not isinstance(field_name, str):
                raise ValueError(
                    "source_fields must contain strings."
                )

            field_name = field_name.strip()

            if not field_name:
                raise ValueError(
                    "source_fields must not contain empty names."
                )

            normalized.append(field_name)

        if len(normalized) != len(set(normalized)):
            raise ValueError(
                "source_fields must not contain duplicates."
            )

        return normalized
