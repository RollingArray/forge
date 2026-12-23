"""
File: update_entity_identity_request_model.py
Title: Update Entity Identity Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define and validate the identity fields for a FORGE specification entity.

Responsibilities:
-----------------
- Carry the list of fields that define entity identity.
- Require at least one identity field.
- Trim surrounding whitespace from field names.
- Reject empty and duplicate identity field names.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

class UpdateEntityIdentityRequest(BaseModel):
    """Request to define the identity fields for a FORGE entity."""

    model_config = ConfigDict(extra="forbid")

    fields: list[str] = Field(
        min_length=1,
    )

    @field_validator("fields")
    @classmethod
    def validate_fields(cls, value: list[str]) -> list[str]:
        """Require non-empty, unique field names."""

        normalized = [field.strip() for field in value]

        if any(not field for field in normalized):
            raise ValueError("identity fields must not be empty.")

        if len(normalized) != len(set(normalized)):
            raise ValueError("identity fields must be unique.")

        return normalized
