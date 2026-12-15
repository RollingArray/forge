"""ai_foreign_key_proposal_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the foreign-key mapping proposed by FORGE AI.

Responsibilities:
-----------------
- Identify the source entity and its participating fields.
- Identify the target entity for the mapping.
- Represent the proposed foreign-key relationship."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

class AIForeignKeyProposalModel(BaseModel):
    """Proposed FORGE foreign key mapping."""

    model_config = ConfigDict(extra="forbid")

    source_entity: str = Field(min_length=1)
    source_fields: list[str] = Field(min_length=1)
    target_entity: str = Field(min_length=1)
