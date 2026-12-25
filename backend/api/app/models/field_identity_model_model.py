"""Field Identity Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Identity generation configuration for an IDENTIFIER field.

Responsibilities:
-----------------
- Declare typed model fields: strategy.
- Provide a structured representation for the relevant FORGE API or service workflow.
- Configure an optional positive starting number for sequential identifiers."""

from __future__ import annotations

from app.constants.specification_vocabulary import Distribution, FieldType, GenerationStrategy, IdentityStrategy, StringCharacterSet, StringGenerator
from app.constants.specification_vocabulary import IDENTITY_STRATEGY_SEQUENTIAL_ID

from pydantic import BaseModel, ConfigDict, Field, model_validator

class FieldIdentityModel(BaseModel):
    """Identity generation configuration for an IDENTIFIER field."""

    model_config = ConfigDict(extra="forbid")

    strategy: IdentityStrategy
    start: int | None = Field(default=None, ge=1, strict=True)

    @model_validator(mode="after")
    def validate_strategy_start(self) -> "FieldIdentityModel":
        if self.strategy == IDENTITY_STRATEGY_SEQUENTIAL_ID:
            if self.start is None:
                self.start = 1
        elif self.start is not None:
            raise ValueError("start is only valid for SEQUENTIAL_ID.")
        return self
