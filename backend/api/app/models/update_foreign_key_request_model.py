"""
File: update_foreign_key_request_model.py
Title: Update Foreign Key Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a request to replace an existing deterministic foreign key mapping.

Responsibilities:
-----------------
- Identify the existing foreign key using its request contract.
- Carry the replacement foreign key definition.
- Compose the existing and replacement foreign key models.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.create_foreign_key_request_model import CreateForeignKeyRequest

from app.models.existing_foreign_key_request_model import ExistingForeignKeyRequest

class UpdateForeignKeyRequest(BaseModel):
    """Request to replace an existing deterministic foreign key mapping."""

    model_config = ConfigDict(extra="forbid")

    existing: ExistingForeignKeyRequest
    foreign_key: CreateForeignKeyRequest
