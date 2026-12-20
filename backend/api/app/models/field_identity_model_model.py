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

from pydantic import BaseModel, ConfigDict, Field, field_validator

class FieldIdentityModel(BaseModel):
    """Identity generation configuration for an IDENTIFIER field."""

    model_config = ConfigDict(extra="forbid")

    strategy: IdentityStrategy
    start: int = Field(default=1, ge=1, strict=True)
