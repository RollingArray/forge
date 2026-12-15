"""Update Constraint Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to replace an existing FORGE constraint.

Responsibilities:
-----------------
- Declare typed model fields: existing, constraint.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.create_constraint_request_model import CreateConstraintRequest

from app.models.delete_constraint_request_model import DeleteConstraintRequest

class UpdateConstraintRequest(BaseModel):
    """Request to replace an existing FORGE constraint."""

    model_config = ConfigDict(extra="forbid")

    existing: DeleteConstraintRequest
    constraint: CreateConstraintRequest
