"""generation_job_record_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the internal persisted representation of a generation job.

Responsibilities:
-----------------
- Store effective AI generation configuration and attempt identity.
- Track preparation, lifecycle, and resume intent.
- Provide the internal job record used by generation services."""

import math
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.models.ai_generation_configuration_model import EffectiveAIGenerationConfiguration
from app.models.generation_preparation_phase_model import GenerationPreparationPhase
from app.models.generation_lifecycle_phase_model import GenerationLifecyclePhase
from app.models.generation_resume_intent_model import GenerationResumeIntent
from app.models.generation_job_response_model import GenerationJobResponse


class GenerationJobRecord(GenerationJobResponse):
    """Internal persisted representation of a generation job."""

    model_config = ConfigDict(extra="forbid")
    ai_generation_configuration: EffectiveAIGenerationConfiguration | None = None

    @model_validator(mode="before")
    @classmethod
    def discard_legacy_throughput(cls, value: Any) -> Any:
        """Accept the legacy persisted computed throughput field.

        Throughput is derived from job data. Older persisted records
        may still contain the previously serialized computed value.
        """
        if not isinstance(value, dict):
            return value

        data = dict(value)

        if "throughput_rows_per_second" not in data:
            return data

        legacy_value = data.pop("throughput_rows_per_second")

        if legacy_value is not None:
            if isinstance(legacy_value, bool) or not isinstance(
                legacy_value, (int, float)
            ):
                raise ValueError(
                    "Legacy throughput_rows_per_second must be a "
                    "finite non-negative number or None"
                )

            try:
                valid = (
                    math.isfinite(legacy_value)
                    and legacy_value >= 0
                )
            except (OverflowError, TypeError):
                valid = False

            if not valid:
                raise ValueError(
                    "Legacy throughput_rows_per_second must be a "
                    "finite non-negative number or None"
                )

        return data

    attempt_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
    )
    preparation_phase: GenerationPreparationPhase | None = None
    lifecycle_phase: GenerationLifecyclePhase | None = None
    resume_intent: GenerationResumeIntent | None = None
