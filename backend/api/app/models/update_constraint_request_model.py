"""
File: update_constraint_request_model.py
Title: Update Constraint Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the request to replace an existing FORGE specification constraint.

Responsibilities:
-----------------
- Identify the existing constraint using its deletion contract.
- Carry the replacement constraint using its creation contract.
- Reject unexpected request properties.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.create_constraint_request_model import CreateConstraintRequest

from app.models.delete_constraint_request_model import DeleteConstraintRequest

class UpdateConstraintRequest(BaseModel):
    """Request to replace an existing FORGE constraint."""

    model_config = ConfigDict(extra="forbid")

    existing: DeleteConstraintRequest
    constraint: CreateConstraintRequest
