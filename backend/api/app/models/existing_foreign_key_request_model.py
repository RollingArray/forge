"""
File: existing_foreign_key_request_model.py
Title: Existing Foreign Key Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Identify an existing FORGE foreign key for update or deletion operations.

Responsibilities:
-----------------
- Carry the foreign key name.
- Trim surrounding whitespace from the supplied name.
- Reject empty or whitespace-only foreign key names.
- Reject unexpected request properties.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

class ExistingForeignKeyRequest(BaseModel):
    """Identify an existing FORGE foreign key by name."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Foreign key name must not be empty.")

        return value
