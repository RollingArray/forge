"""ai_field_generation_proposal_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines proposed field-generation settings returned by FORGE AI.

Responsibilities:
-----------------
- Represent the proposed generation strategy and distribution.
- Specify a string generator when applicable.
- Carry optional parameters for the selected generation approach."""

from __future__ import annotations

from typing import Any, Literal

from app.constants.specification_vocabulary import Distribution, FieldType, GenerationStrategy, IdentityStrategy, StringGenerator

from pydantic import BaseModel, ConfigDict, Field

class AIFieldGenerationProposalModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strategy: GenerationStrategy | None = None
    distribution: Distribution | None = None
    generator: StringGenerator | None = None
    parameters: dict[str, Any] | None = None
