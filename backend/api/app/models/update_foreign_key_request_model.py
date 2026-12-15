"""Update Foreign Key Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to replace an existing deterministic foreign key mapping.

Responsibilities:
-----------------
- Declare typed model fields: existing, foreign_key.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.create_foreign_key_request_model import CreateForeignKeyRequest

from app.models.existing_foreign_key_request_model import ExistingForeignKeyRequest

class UpdateForeignKeyRequest(BaseModel):
    """Request to replace an existing deterministic foreign key mapping."""

    model_config = ConfigDict(extra="forbid")

    existing: ExistingForeignKeyRequest
    foreign_key: CreateForeignKeyRequest
