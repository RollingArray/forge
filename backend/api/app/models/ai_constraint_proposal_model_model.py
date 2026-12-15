"""ai_constraint_proposal_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the structured constraint proposed by FORGE AI.

Responsibilities:
-----------------
- Identify the entity and field to which the constraint applies.
- Represent the constraint operator and proposed value.
- Use the shared specification constraint vocabulary."""

from __future__ import annotations

from app.constants.specification_vocabulary import ConstraintOperator

from pydantic import BaseModel, ConfigDict, Field

class AIConstraintProposalModel(BaseModel):
    """Proposed FORGE field constraint."""

    model_config = ConfigDict(extra="forbid")

    entity: str = Field(min_length=1)
    field: str = Field(min_length=1)
    operator: ConstraintOperator
    value: str | int | float | bool
