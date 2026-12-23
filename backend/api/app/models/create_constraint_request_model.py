"""
File: create_constraint_request_model.py
Title: Create Constraint Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define and validate a request to create a FORGE specification constraint.

Responsibilities:
-----------------
- Identify the entity and field to which the constraint applies.
- Represent the constraint operator and comparison value.
- Normalize entity and field names by trimming whitespace.
- Reject empty entity and field identifiers.
"""

from __future__ import annotations

from app.constants.specification_vocabulary import ConstraintOperator

from pydantic import BaseModel, ConfigDict, Field, field_validator

class CreateConstraintRequest(BaseModel):
    """Request to create a FORGE constraint."""

    model_config = ConfigDict(extra="forbid")

    entity: str = Field(min_length=1)
    field: str = Field(min_length=1)
    operator: ConstraintOperator
    value: str | int | float | bool

    @field_validator("entity", "field")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Value must not be empty.")

        return value
