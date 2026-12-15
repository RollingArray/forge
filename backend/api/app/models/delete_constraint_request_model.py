"""Delete Constraint Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Identifies an existing FORGE constraint.

Responsibilities:
-----------------
- Declare typed model fields: entity, field, operator, value.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from __future__ import annotations

from app.constants.specification_vocabulary import ConstraintOperator

from pydantic import BaseModel, ConfigDict, Field, field_validator

class DeleteConstraintRequest(BaseModel):
    """Identifies an existing FORGE constraint."""

    model_config = ConfigDict(extra="forbid")

    entity: str = Field(min_length=1)
    field: str = Field(min_length=1)
    operator: ConstraintOperator
    value: str | int | float | bool
