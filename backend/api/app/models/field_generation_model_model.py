"""Field Generation Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Generation configuration for a FORGE field.

Responsibilities:
-----------------
- Declare typed model fields: strategy, distribution, generator, parameters.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from __future__ import annotations

from typing import Any

from app.constants.specification_vocabulary import Distribution, FieldType, GenerationStrategy, IdentityStrategy, StringCharacterSet, StringGenerator

from pydantic import BaseModel, ConfigDict, Field, field_validator

class FieldGenerationModel(BaseModel):
    """Generation configuration for a FORGE field."""

    model_config = ConfigDict(extra="forbid")

    strategy: GenerationStrategy | None = None
    distribution: Distribution | None = None
    generator: StringGenerator | None = None
    parameters: dict[str, Any] | None = None
