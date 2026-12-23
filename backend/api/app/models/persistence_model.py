"""
File: persistence_model.py
Title: Persistence Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the common immutable and strict Pydantic configuration for persisted models.

Responsibilities:
-----------------
- Reject properties not declared by the persisted model.
- Prevent mutation after model construction.
- Validate assignments according to the shared model configuration.
- Provide a common base for persistence model definitions.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class PersistenceModel(BaseModel):
    """Common strict configuration for persisted models."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        validate_assignment=True,
    )
