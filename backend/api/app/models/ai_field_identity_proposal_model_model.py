"""ai_field_identity_proposal_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the identity strategy proposed for a field.

Responsibilities:
-----------------
- Represent the proposed identity strategy.
- Use the shared specification identity vocabulary.
- Provide a typed component for AI field proposals."""

from __future__ import annotations

from app.constants.specification_vocabulary import Distribution, FieldType, GenerationStrategy, IdentityStrategy, StringGenerator

from pydantic import BaseModel, ConfigDict, Field

class AIFieldIdentityProposalModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strategy: IdentityStrategy
