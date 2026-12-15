"""Specification Foreign Key Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Compatibility exports for specification_foreign_key_model.

Responsibilities:
-----------------
- Re-export model definitions from their dedicated modules.
- Preserve established import paths for existing FORGE application code.
- Keep model ownership and implementation in the dedicated model modules."""

from __future__ import annotations

from app.models.create_foreign_key_request_model import CreateForeignKeyRequest
from app.models.existing_foreign_key_request_model import ExistingForeignKeyRequest
from app.models.update_foreign_key_request_model import UpdateForeignKeyRequest
