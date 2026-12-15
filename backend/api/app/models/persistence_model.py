"""Persistence Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the common strict configuration model used by persisted FORGE models.

Responsibilities:
-----------------
- Provide shared configuration behavior for persisted models.
- Apply common validation and model configuration rules."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class PersistenceModel(BaseModel):
    """Common strict configuration for persisted models."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        validate_assignment=True,
    )
