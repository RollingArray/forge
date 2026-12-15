"""generation_log_stage_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines stage values used by generation activity entries.

Responsibilities:
-----------------
- Provide the shared generation log stage enumeration.
- Classify the stage associated with a recorded activity.
- Keep stage values consistent across persisted and public log models."""

from enum import StrEnum


class GenerationLogStage(StrEnum):
    PREPARING = "PREPARING"
    ENTITY_GENERATION = "ENTITY_GENERATION"
    CHUNK_GENERATION = "CHUNK_GENERATION"
    FIELD_GENERATION = "FIELD_GENERATION"
    SEMANTIC_GENERATION = "SEMANTIC_GENERATION"
    CHUNK_COMMITTED = "CHUNK_COMMITTED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
