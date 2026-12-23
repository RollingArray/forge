"""
File: field_generation_model_model.py
Title: Field Generation Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent the generation configuration associated with a FORGE specification field.

Responsibilities:
-----------------
- Represent the selected generation strategy.
- Carry an optional probability distribution.
- Represent the selected string generator.
- Expose optional strategy-specific generation parameters.
- Reject unexpected configuration properties.
"""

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
