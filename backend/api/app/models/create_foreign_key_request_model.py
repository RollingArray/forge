"""
File: create_foreign_key_request_model.py
Title: Create Foreign Key Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define and validate a deterministic foreign key creation request.

Responsibilities:
-----------------
- Identify the source entity and its participating fields.
- Identify the target entity for the foreign key mapping.
- Normalize source and target entity names.
- Reject empty or duplicate source field names.
- Ensure source field entries are valid non-empty strings.
"""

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
