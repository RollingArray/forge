"""
File: delete_constraint_request_model.py
Title: Delete Constraint Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the identifying details of an existing FORGE constraint.

Responsibilities:
-----------------
- Identify the entity and field associated with the constraint.
- Represent the constraint operator and comparison value.
- Provide the identifying contract required by constraint deletion workflows.
"""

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
