"""generation_semantic_call_progress_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines telemetry for one semantic generation call.

Responsibilities:
-----------------
- Identify the field and semantic call sequence.
- Record requested and returned value counts.
- Expose elapsed time and whether the call was a refill."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationSemanticCallProgress(BaseModel):
    """Telemetry for one semantic Ollama call."""

    field: str
    call_number: int = Field(ge=1)
    requested_count: int = Field(ge=1)
    returned_count: int = Field(default=0, ge=0)
    elapsed_seconds: float | None = Field(default=None, ge=0)
    refill: bool = False
