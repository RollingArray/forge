"""
generation_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the data models used by generation planning, execution, and API workflows.

Responsibilities:
------------------
- Represent generation readiness, jobs, entities, and chunk progress.
- Define generation lifecycle, status, and control-related data structures.
- Validate generation API payloads and persisted job records.
"""

import math
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    model_validator,
)

from app.models.ai_generation_configuration_model import EffectiveAIGenerationConfiguration

from app.constants.generation import DEFAULT_GENERATION_CHUNK_SIZE


class GenerationEntityReadiness(BaseModel):
    """Readiness information for one entity."""

    entity_name: str
    target_rows: int = Field(ge=0)
    generation_order: int = Field(ge=0)
    dependencies: list[str] = Field(default_factory=list)


class GenerationReadinessResponse(BaseModel):
    """Structured readiness information for data generation."""

    data_model_id: str
    ready: bool
    entity_count: int = Field(ge=0)
    total_target_rows: int = Field(ge=0)
    generation_order: list[str] = Field(default_factory=list)
    entities: list[GenerationEntityReadiness] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    generation: dict[str, Any] = Field(default_factory=dict)


from datetime import datetime
from enum import StrEnum


class GenerationJobStatus(StrEnum):
    """Lifecycle state of a generation job."""
    PREPARING = "PREPARING"

    CREATED = "CREATED"
    PLANNING = "PLANNING"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    INTERRUPTED = "INTERRUPTED"
    COMPLETED = "COMPLETED"
    PARTIALLY_COMPLETED = "PARTIALLY_COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class GenerationPreparationPhase(StrEnum):
    """Durable preparation progress before worker execution."""

    CHECKPOINT_PENDING = "CHECKPOINT_PENDING"
    CHECKPOINT_READY = "CHECKPOINT_READY"


class GenerationLifecyclePhase(StrEnum):
    """Durable phase of generation job execution."""

    PREPARING = "PREPARING"
    GENERATING = "GENERATING"
    FINALIZING = "FINALIZING"


class GenerationResumeIntent(BaseModel):
    """Durable intent to supersede a generation execution attempt."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        strict=True,
    )

    previous_attempt_id: str = Field(min_length=1, max_length=128)
    new_attempt_id: str = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def validate_attempt_transition(self) -> "GenerationResumeIntent":
        if not self.previous_attempt_id.strip():
            raise ValueError("previous_attempt_id must not be blank.")

        if not self.new_attempt_id.strip():
            raise ValueError("new_attempt_id must not be blank.")

        if self.previous_attempt_id == self.new_attempt_id:
            raise ValueError(
                "A resume intent must use a different new attempt ID."
            )

        return self


class GenerationEntityStatus(StrEnum):
    """Lifecycle state of one entity within a generation job."""

    NOT_STARTED = "NOT_STARTED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class GenerationSemanticCallProgress(BaseModel):
    """Telemetry for one semantic Ollama call."""

    field: str
    call_number: int = Field(ge=1)
    requested_count: int = Field(ge=1)
    returned_count: int = Field(default=0, ge=0)
    elapsed_seconds: float | None = Field(default=None, ge=0)
    refill: bool = False


class GenerationChunkProgress(BaseModel):
    """Execution telemetry for one generation chunk."""

    chunk_number: int = Field(ge=1)
    target_rows: int = Field(ge=0)
    generated_rows: int = Field(default=0, ge=0)
    status: GenerationEntityStatus = GenerationEntityStatus.NOT_STARTED
    elapsed_seconds: float | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)
    throughput_rows_per_second: float | None = Field(default=None, ge=0)
    unique_semantic_calls: list[GenerationSemanticCallProgress] = Field(
        default_factory=list,
    )


class GenerationEntityProgress(BaseModel):
    """Execution progress for one entity."""

    entity_name: str
    target_rows: int = Field(ge=0)
    generated_rows: int = Field(default=0, ge=0)
    chunk_size: int = Field(default=DEFAULT_GENERATION_CHUNK_SIZE, ge=1)
    completed_chunks: int = Field(default=0, ge=0)
    total_chunks: int = Field(default=0, ge=0)
    status: GenerationEntityStatus = GenerationEntityStatus.NOT_STARTED
    elapsed_seconds: float | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)
    throughput_rows_per_second: float | None = Field(default=None, ge=0)
    vocabulary_semantic_calls: list[GenerationSemanticCallProgress] = Field(
        default_factory=list,
    )
    chunks: list[GenerationChunkProgress] = Field(
        default_factory=list,
    )


class GenerationValidationSummary(BaseModel):
    valid: bool
    entity_count: int = Field(ge=0)
    expected_rows: int = Field(ge=0)
    generated_rows: int = Field(ge=0)
    error_count: int = Field(ge=0)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    evidence: dict[str, Any] = Field(default_factory=dict)


class GenerationValidationResponse(BaseModel):
    """Validation report for a generation job."""

    data_model_id: str
    job_id: str
    validation: GenerationValidationSummary | None = None



class GenerationValidationSummaryResponse(BaseModel):
    """Compact validation metrics for the Results summary screen."""

    data_model_id: str
    job_id: str
    valid: bool | None = None
    rows_validated: int = Field(default=0, ge=0)
    expected_rows: int = Field(default=0, ge=0)
    entities_checked: int = Field(default=0, ge=0)
    relationships_checked: int = Field(default=0, ge=0)
    constraints_checked: int = Field(default=0, ge=0)
    error_count: int = Field(default=0, ge=0)
    warning_count: int = Field(default=0, ge=0)


class GenerationQualityProfile(BaseModel):
    """Measured quality profile for a completed generation."""

    population_fidelity: dict[str, Any] = Field(default_factory=dict)
    distribution_fidelity: dict[str, Any] = Field(default_factory=dict)
    relationship_fidelity: dict[str, Any] = Field(default_factory=dict)
    identity_space_utilization: dict[str, Any] = Field(default_factory=dict)
    statistical_fidelity: dict[str, Any] = Field(default_factory=dict)
    performance: dict[str, Any] = Field(default_factory=dict)
    validation: dict[str, Any] = Field(default_factory=dict)


class GenerationQualityDimensions(BaseModel):
    """Measured quality dimensions, excluding validation evidence."""

    population_fidelity: dict[str, Any] = Field(default_factory=dict)
    distribution_fidelity: dict[str, Any] = Field(default_factory=dict)
    relationship_fidelity: dict[str, Any] = Field(default_factory=dict)
    identity_space_utilization: dict[str, Any] = Field(default_factory=dict)
    statistical_fidelity: dict[str, Any] = Field(default_factory=dict)
    performance: dict[str, Any] = Field(default_factory=dict)


class GenerationQualityResponse(BaseModel):
    """Quality measurements for a generation job."""

    data_model_id: str
    job_id: str
    quality: GenerationQualityDimensions | None = None



class GenerationQualityMetricSummary(BaseModel):
    """One compact metric displayed in the Results quality summary."""

    value: float | int | None = None
    measurement_status: str


class GenerationQualitySummaryResponse(BaseModel):
    """Compact quality metrics for the Results summary screen."""

    data_model_id: str
    job_id: str
    population_fidelity: GenerationQualityMetricSummary
    relationship_count: GenerationQualityMetricSummary
    distribution_count: GenerationQualityMetricSummary
    statistical_count: GenerationQualityMetricSummary
    throughput: GenerationQualityMetricSummary
    identity_count: GenerationQualityMetricSummary


class GenerationJobResponse(BaseModel):
    """Production API representation of a generation job."""

    data_model_id: str
    job_id: str
    status: GenerationJobStatus

    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None

    total_target_rows: int = Field(ge=0)
    total_generated_rows: int = Field(default=0, ge=0)
    progress: float = Field(default=0.0, ge=0.0, le=1.0)
    elapsed_seconds: float | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)

    entities: list[GenerationEntityProgress] = Field(
        default_factory=list,
    )
    validation: GenerationValidationSummary | None = None
    quality: GenerationQualityProfile | None = None

    error: str | None = None

    @computed_field
    @property
    def throughput_rows_per_second(self) -> float | None:
        if (
            self.started_at is None
            or self.completed_at is None
            or self.total_generated_rows <= 0
        ):
            return None

        if self.elapsed_seconds is None or self.elapsed_seconds <= 0:
            return None

        return self.total_generated_rows / self.elapsed_seconds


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



class GenerationExecutionSummaryResponse(BaseModel):
    """Compact execution metrics for the Results summary screen."""

    data_model_id: str
    job_id: str
    status: GenerationJobStatus
    total_target_rows: int = Field(ge=0)
    total_generated_rows: int = Field(default=0, ge=0)
    elapsed_seconds: float | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)
    entity_count: int = Field(default=0, ge=0)
    completed_entity_count: int = Field(default=0, ge=0)
    failed_entity_count: int = Field(default=0, ge=0)

    @computed_field
    @property
    def throughput_rows_per_second(self) -> float | None:
        if (
            self.total_generated_rows <= 0
            or self.elapsed_seconds is None
            or self.elapsed_seconds <= 0
        ):
            return None

        return self.total_generated_rows / self.elapsed_seconds


class GenerationArtifactResponse(BaseModel):
    """One generated CSV artifact."""

    entity_name: str
    filename: str
    rows: int = Field(ge=0)
    size_bytes: int = Field(ge=0)


class GenerationArtifactPreviewResponse(BaseModel):
    """Preview of one generated CSV artifact."""

    entity_name: str
    filename: str
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    total_rows: int = Field(ge=0)
    preview_rows: int = Field(ge=0)


class GenerationArtifactPageResponse(BaseModel):
    """One bounded page of rows from a generated CSV artifact."""

    entity_name: str
    filename: str
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    total_rows: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)
    search: str = ""


class GenerationEntityResult(BaseModel):
    entity_name: str
    target_rows: int = Field(ge=0)
    generated_rows: int = Field(ge=0)
    elapsed_seconds: float | None = Field(default=None, ge=0)
    peak_memory_mb: float | None = Field(default=None, ge=0)
    throughput_rows_per_second: float | None = Field(default=None, ge=0)
    vocabulary_semantic_calls: list[GenerationSemanticCallProgress] = Field(
        default_factory=list,
    )
    chunks: list[GenerationChunkProgress] = Field(default_factory=list)


class GenerationResult(BaseModel):
    data_model_id: str
    job_id: str
    status: GenerationJobStatus
    seed: int
    scenario: str
    requested_rows: int = Field(ge=0)
    generated_rows: int = Field(ge=0)
    elapsed_seconds: float = Field(ge=0)
    entities: list[GenerationEntityResult] = Field(default_factory=list)
    validation: GenerationValidationSummary
    quality: GenerationQualityProfile | None = None

