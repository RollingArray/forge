"""
File: generation.py
Generation API

Author:
-------
Ranjoy Sen

Purpose:
--------
Exposes the HTTP and event-streaming API for synthetic data generation and post-generation analysis.

Responsibilities:
-----------------
- Provide generation readiness, planning, and job lifecycle endpoints.
- Expose job status, controls, logs, checkpoints, and generated artifacts.
- Queue and report independent validation and quality analysis workflows.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from collections.abc import AsyncIterator
from csv import DictReader
from pathlib import Path



from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import FileResponse, StreamingResponse

from app.core.authentication_dependency import get_authenticated_user
from app.constants.activity import ActivityType
from app.repositories.json_data_model_repository import JsonDataModelRepository
from app.repositories.file_lock import FileLockTimeout
from app.services.activity.activity_service import ActivityService
from app.interfaces.auth_user import AuthUser
from app.models.generation_model import (
    GenerationArtifactPreviewResponse,
    GenerationArtifactPageResponse,
    GenerationArtifactResponse,
    GenerationJobResponse,
    GenerationExecutionSummaryResponse,
    GenerationValidationResponse,
    GenerationValidationSummary,
    GenerationAnalysisStatusResponse,
    GenerationValidationSummaryResponse,
    GenerationQualityDimensions,
    GenerationQualityResponse,
    GenerationQualityMetricSummary,
    GenerationQualitySummaryResponse,
    GenerationEntityStatus,
    GenerationJobStatus,
    GenerationReadinessResponse,
)
from app.models.generation_log_model import GenerationLogEntryResponse, GenerationLogResponse
from app.models.generation_persistence import GenerationCheckpointManifest
from app.core.ai_settings import load_ai_configuration
from app.services.ai.service import AIService
from app.services.ai.generation_configuration_service import AIGenerationConfigurationService
from app.services.data_model.data_model_access_service import DataModelAccessService
from app.services.generation.orchestration.service import GenerationService
from app.services.generation.events.event_broker import (
    GenerationEventBroker,
    SSE_DIAGNOSTICS_ENABLED,
)
from app.services.generation.persistence.checkpoint_store import GenerationCheckpointStore
from app.services.generation.analysis.status_store import GenerationAnalysisStatusStore
from app.services.generation.analysis.event_broker import GenerationAnalysisEventBroker
from app.services.generation.analysis.coordinator import GenerationAnalysisCoordinator
from app.services.generation.analysis.validation_service import GenerationValidationAnalysisService
from app.services.generation.analysis.quality_service import GenerationQualityAnalysisService
from app.services.generation.persistence.validation_store import GenerationValidationStore
from app.services.generation.persistence.quality_store import GenerationQualityStore
from app.services.generation.artifacts.writer import GenerationArtifactWriter
from app.services.ollama.provider import OllamaAIProvider
from app.services.specification.validation.errors import SpecificationValidationError


def _count_csv_data_rows(path: Path) -> int:
    with path.open("r", newline="", encoding="utf-8") as file:
        return sum(1 for _ in DictReader(file))


def _ensure_job_contains_artifact_entity(
    job: GenerationJobResponse,
    entity_name: str,
) -> None:
    """Ensure an artifact entity belongs to the requested generation job."""

    if not any(
        entity.entity_name == entity_name
        for entity in job.entities
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generated artifact not found.",
        )



logger = logging.getLogger(__name__)


def _sse_event_purpose(event_type: str, data: dict) -> str:
    if event_type == "GENERATION_ACTIVITY":
        return f"{data.get('stage', 'UNKNOWN')}:{data.get('status', 'UNKNOWN')}"
    return {
        "JOB_SNAPSHOT": "Initial generation job state",
        "CHUNK_COMMITTED": "Live generated-row and checkpoint progress",
        "ENTITY_COMPLETED": "Entity completion and progress",
        "GENERATION_COMPLETED": "Final generation status",
        "SEMANTIC_CALL_STARTED": "Active semantic call indicator",
        "SEMANTIC_CALL_PROGRESS": "Live semantic attempt progress",
    }.get(event_type, "Generation event")


router = APIRouter(
    prefix="/data-models",
    tags=["Generation"],
)

ai_service = AIService(
    provider=OllamaAIProvider(
        configuration=load_ai_configuration(),
    ),
)

ai_generation_configuration_service = AIGenerationConfigurationService()

generation_event_broker = GenerationEventBroker(
    diagnostics_enabled=SSE_DIAGNOSTICS_ENABLED,
)

generation_service = GenerationService(
    ai_service=ai_service,
    ai_generation_configuration_service=ai_generation_configuration_service,
    event_broker=generation_event_broker,
)

data_model_access_service = DataModelAccessService()
activity_service = ActivityService()
data_model_repository = JsonDataModelRepository()
artifact_writer = GenerationArtifactWriter()
checkpoint_store = GenerationCheckpointStore()

generation_analysis_status_store = GenerationAnalysisStatusStore()
generation_analysis_event_broker = GenerationAnalysisEventBroker()
generation_validation_store = GenerationValidationStore()
generation_quality_store = GenerationQualityStore()

generation_analysis_coordinator = GenerationAnalysisCoordinator(
    status_store=generation_analysis_status_store,
    event_broker=generation_analysis_event_broker,
    validation_service=GenerationValidationAnalysisService(
        validation_store=generation_validation_store,
    ),
    quality_service=GenerationQualityAnalysisService(
        quality_store=generation_quality_store,
    ),
)


def _execute_generation_job_and_record_activity(
    data_model_id: str,
    job_id: str,
    attempt_id: str,
    actor_user_id: str,
) -> None:
    """Execute a generation job and record its persisted terminal outcome."""

    try:
        generation_service.execute_job(data_model_id, job_id, attempt_id=attempt_id)
    except Exception:
        # The worker normally persists its own terminal status. If an
        # unexpected exception escapes, inspect that persisted status rather
        # than manufacturing a completion or failure activity.
        pass

    job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )
    if job is None:
        return

    terminal_types = {
        GenerationJobStatus.COMPLETED,
        GenerationJobStatus.PARTIALLY_COMPLETED,
        GenerationJobStatus.FAILED,
    }
    if job.status not in terminal_types:
        return

    data_model = data_model_repository.get_by_id_any(data_model_id)
    if data_model is None:
        return

    is_failed = job.status == GenerationJobStatus.FAILED
    is_partial = job.status == GenerationJobStatus.PARTIALLY_COMPLETED

    activity_type = (
        ActivityType.GENERATION_FAILED
        if is_failed
        else ActivityType.GENERATION_PARTIALLY_COMPLETED
        if is_partial
        else ActivityType.GENERATION_COMPLETED
    )
    title = (
        "Generation failed"
        if is_failed
        else "Generation partially completed"
        if is_partial
        else "Generation completed"
    )
    description = (
        f"Generation for data model '{data_model.name}' "
        f"{'failed' if is_failed else 'partially completed' if is_partial else 'completed'}: "
        f"{job.total_generated_rows} of {job.total_target_rows} rows generated."
    )

    activity_service.record(
        owner_user_id=data_model.owner_user_id,
        actor_user_id=actor_user_id,
        activity_type=activity_type,
        title=title,
        description=description,
        data_model_id=data_model_id,
        job_id=job.job_id,
        metadata={
            "status": job.status.value,
            "generated_rows": job.total_generated_rows,
            "requested_rows": job.total_target_rows,
            "progress": job.progress,
            "elapsed_seconds": job.elapsed_seconds,
            "error": job.error,
        },
    )


@router.get(
    "/{data_model_id}/generation/readiness",
    response_model=GenerationReadinessResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_readiness(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationReadinessResponse:
    """Return generation readiness for a Data Model."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        readiness = generation_service.get_readiness(
            data_model_id=data_model_id,
        )
    except SpecificationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.result,
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if readiness is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return readiness


@router.post(
    "/{data_model_id}/generation",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_generation_job(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationJobResponse:
    """Create a generation job without executing it yet."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        job = generation_service.create_job(
            data_model_id=data_model_id,
            user_id=user.user_id,
        )
    except SpecificationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.result,
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return job

@router.get(
    "/{data_model_id}/generation",
    response_model=list[GenerationJobResponse],
    status_code=status.HTTP_200_OK,
)
async def list_generation_jobs(
    data_model_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> list[GenerationJobResponse]:
    """List generation jobs for a data model the user can generate."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    return generation_service.list_jobs(data_model_id=data_model_id)


@router.get(
    "/{data_model_id}/generation/{job_id}",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_job(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationJobResponse:
    """Return the current execution state of a generation job."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(data_model_id=data_model_id, job_id=job_id)

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    return job


@router.get(
    "/{data_model_id}/generation/{job_id}/execution/summary",
    response_model=GenerationExecutionSummaryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_execution_summary(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationExecutionSummaryResponse:
    """Return compact execution metrics for the Results summary screen."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    entities = job.entities
    return GenerationExecutionSummaryResponse(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        status=job.status,
        total_target_rows=job.total_target_rows,
        total_generated_rows=job.total_generated_rows,
        elapsed_seconds=job.elapsed_seconds,
        peak_memory_mb=job.peak_memory_mb,
        entity_count=len(entities),
        completed_entity_count=sum(
            entity.status == GenerationEntityStatus.COMPLETED
            for entity in entities
        ),
        failed_entity_count=sum(
            entity.status == GenerationEntityStatus.FAILED
            for entity in entities
        ),
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/validation",
    response_model=GenerationValidationResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_validation(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationValidationResponse:
    """Return validation results for a generation job."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    return GenerationValidationResponse(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        validation=(
            GenerationValidationSummary.model_validate(validation_data)
            if (validation_data := generation_validation_store.get(
                data_model_id=data_model_id,
                job_id=job_id,
            )) is not None
            else None
        ),
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/validation/summary",
    response_model=GenerationValidationSummaryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_validation_summary(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationValidationSummaryResponse:
    """Return only the metrics displayed in the Results validation summary."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    validation = generation_validation_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if validation is None:
        validation_data = {}
    elif isinstance(validation, dict):
        validation_data = validation
    elif hasattr(validation, "model_dump"):
        validation_data = validation.model_dump()
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unsupported validation result format.",
        )

    evidence = validation_data.get("evidence")
    if not isinstance(evidence, dict):
        evidence = {}

    foreign_keys = evidence.get("foreign_keys")
    if not isinstance(foreign_keys, dict):
        foreign_keys = {}

    constraints = evidence.get("constraints")
    if not isinstance(constraints, dict):
        constraints = {}

    warnings = validation_data.get("warnings")
    if not isinstance(warnings, list):
        warnings = []

    return GenerationValidationSummaryResponse(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        valid=validation_data.get("valid"),
        rows_validated=validation_data.get("generated_rows", 0),
        expected_rows=validation_data.get("expected_rows", 0),
        entities_checked=validation_data.get("entity_count", 0),
        relationships_checked=foreign_keys.get("relationships_checked", 0),
        constraints_checked=constraints.get("constraints_checked", 0),
        error_count=validation_data.get("error_count", 0),
        warning_count=len(warnings),
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/quality",
    response_model=GenerationQualityResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_quality(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationQualityResponse:
    """Return measured quality dimensions for a generation job."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    quality_data = generation_quality_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
    )
    quality = (
        GenerationQualityDimensions.model_validate(quality_data)
        if quality_data is not None
        else None
    )

    return GenerationQualityResponse(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        quality=quality,
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/quality/summary",
    response_model=GenerationQualitySummaryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_quality_summary(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationQualitySummaryResponse:
    """Return only the six metrics displayed in the Results quality summary."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    def metric(
        dimension: dict | None,
        value_key: str,
    ) -> GenerationQualityMetricSummary:
        """Extract a summary value without exposing detailed dimension data."""

        if not isinstance(dimension, dict):
            return GenerationQualityMetricSummary(
                value=None,
                measurement_status="UNAVAILABLE",
            )

        value = dimension.get(value_key)
        explicit_status = dimension.get("measurement_status")

        if explicit_status:
            measurement_status = str(explicit_status)
        elif dimension.get("available") is False or value is None:
            measurement_status = "UNAVAILABLE"
        else:
            measurement_status = "AVAILABLE"

        return GenerationQualityMetricSummary(
            value=value,
            measurement_status=measurement_status,
        )

    quality = generation_quality_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    def dimension(name: str) -> dict | None:
        if quality is None:
            return None

        if isinstance(quality, dict):
            value = quality.get(name)
        else:
            value = getattr(quality, name, None)

        return value if isinstance(value, dict) else None

    return GenerationQualitySummaryResponse(
        data_model_id=job.data_model_id,
        job_id=job.job_id,
        population_fidelity=metric(
            dimension("population_fidelity"),
            "fidelity_rate",
        ),
        relationship_count=metric(
            dimension("relationship_fidelity"),
            "relationships_analyzed",
        ),
        distribution_count=metric(
            dimension("distribution_fidelity"),
            "fields_analyzed",
        ),
        statistical_count=metric(
            dimension("statistical_fidelity"),
            "numeric_fields_analyzed",
        ),
        throughput=metric(
            dimension("performance"),
            "rows_per_second",
        ),
        identity_count=metric(
            dimension("identity_space_utilization"),
            "entities_analyzed",
        ),
    )


def _require_analysis_job(
    *,
    data_model_id: str,
    job_id: str,
    user: AuthUser,
):
    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )
    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )
    return job


def _analysis_status_response_from_record(
    *,
    data_model_id: str,
    job_id: str,
    analysis_type: str,
    record,
) -> GenerationAnalysisStatusResponse:
    if record is None:
        return GenerationAnalysisStatusResponse(
            data_model_id=data_model_id,
            job_id=job_id,
            analysis_type=analysis_type,
            status="NOT_RUN",
        )

    return GenerationAnalysisStatusResponse(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
        status=record.status,
        run_id=record.run_id,
        attempt_count=record.attempt_count,
        queued_at=record.queued_at,
        started_at=record.started_at,
        completed_at=record.completed_at,
        error=record.error,
        progress=getattr(record, "progress", None),
    )


def _analysis_status_response(
    *,
    data_model_id: str,
    job_id: str,
    analysis_type: str,
) -> GenerationAnalysisStatusResponse:
    record = generation_analysis_status_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
    )
    return _analysis_status_response_from_record(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
        record=record,
    )


def _queue_generation_analysis(
    *,
    data_model_id: str,
    job_id: str,
    analysis_type: str,
    user: AuthUser,
) -> GenerationAnalysisStatusResponse:
    job = _require_analysis_job(
        data_model_id=data_model_id,
        job_id=job_id,
        user=user,
    )
    if job.status != GenerationJobStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Analysis is available only after generation is completed.",
        )

    record, should_schedule = generation_analysis_status_store.queue(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
    )
    if should_schedule:
        generation_analysis_coordinator.submit(record)

    return _analysis_status_response_from_record(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
        record=record,
    )


@router.post(
    "/{data_model_id}/generation/{job_id}/validation",
    response_model=GenerationAnalysisStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def run_generation_validation(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationAnalysisStatusResponse:
    """Queue validation explicitly, without changing generation state."""
    return _queue_generation_analysis(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type="validation",
        user=user,
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/validation/status",
    response_model=GenerationAnalysisStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_validation_status(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationAnalysisStatusResponse:
    _require_analysis_job(
        data_model_id=data_model_id,
        job_id=job_id,
        user=user,
    )
    return _analysis_status_response(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type="validation",
    )


@router.post(
    "/{data_model_id}/generation/{job_id}/quality",
    response_model=GenerationAnalysisStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def run_generation_quality(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationAnalysisStatusResponse:
    """Queue quality analysis explicitly, independently of validation."""
    return _queue_generation_analysis(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type="quality",
        user=user,
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/quality/status",
    response_model=GenerationAnalysisStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_quality_status(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationAnalysisStatusResponse:
    _require_analysis_job(
        data_model_id=data_model_id,
        job_id=job_id,
        user=user,
    )
    return _analysis_status_response(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type="quality",
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/{analysis_type}/events",
    status_code=status.HTTP_200_OK,
)
async def stream_generation_analysis_events(
    data_model_id: str,
    job_id: str,
    analysis_type: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> StreamingResponse:
    """Stream persisted validation or quality analysis status updates."""

    if analysis_type not in {"validation", "quality"}:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis stream not found.",
        )

    _require_analysis_job(
        data_model_id=data_model_id,
        job_id=job_id,
        user=user,
    )

    initial_record = generation_analysis_status_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
        analysis_type=analysis_type,
    )
    if initial_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis has not been started.",
        )

    async def event_stream() -> AsyncIterator[str]:
        """Subscribe to the current run before refreshing its snapshot."""

        current_record = initial_record
        queue = None
        subscribed_run_id = None

        try:
            # A retry may replace the run between the initial lookup and
            # subscription. Re-subscribe until the refreshed record matches.
            while True:
                subscribed_run_id = current_record.run_id
                queue = generation_analysis_event_broker.subscribe(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    analysis_type=analysis_type,
                    run_id=subscribed_run_id,
                )

                refreshed = generation_analysis_status_store.get(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    analysis_type=analysis_type,
                )

                if refreshed is None:
                    return

                if refreshed.run_id == subscribed_run_id:
                    current_record = refreshed
                    break

                generation_analysis_event_broker.unsubscribe(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    analysis_type=analysis_type,
                    run_id=subscribed_run_id,
                    queue=queue,
                )
                queue = None
                current_record = refreshed

            yield (
                "event: ANALYSIS_SNAPSHOT\n"
                f"data: {current_record.model_dump_json()}\n\n"
            )

            if current_record.status in {"COMPLETED", "FAILED"}:
                return

            while True:
                try:
                    event = await asyncio.wait_for(
                        queue.get(),
                        timeout=15.0,
                    )
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue

                yield (
                    f"event: {event.event_type}\n"
                    f"data: {json.dumps(event.data)}\n\n"
                )

                if event.data.get("status") in {"COMPLETED", "FAILED"}:
                    return

        finally:
            if queue is not None and subscribed_run_id is not None:
                generation_analysis_event_broker.unsubscribe(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    analysis_type=analysis_type,
                    run_id=subscribed_run_id,
                    queue=queue,
                )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/log",
    response_model=GenerationLogResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_log(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationLogResponse:
    """Return durable generation activity without internal tracebacks."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    document = generation_service.get_generation_log(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job or log not found.",
        )

    return GenerationLogResponse(
        data_model_id=document.data_model_id,
        job_id=document.job_id,
        entries=[
            GenerationLogEntryResponse.model_validate(
                entry.model_dump(
                    mode="json",
                    exclude_none=True,
                )
            )
            for entry in document.entries
        ],
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/checkpoint",
    status_code=status.HTTP_200_OK,
    response_model=GenerationCheckpointManifest,
)
async def get_generation_checkpoint(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationCheckpointManifest:
    """Return the durable checkpoint for a generation job."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    checkpoint = checkpoint_store.get(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if checkpoint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation checkpoint not found.",
        )

    return checkpoint


@router.get(
    "/{data_model_id}/generation/{job_id}/events",
    status_code=status.HTTP_200_OK,
)
async def stream_generation_events(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> StreamingResponse:
    """Stream live generation events for one generation job."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    async def event_stream() -> AsyncIterator[str]:
        """Subscribe before sending a fresh snapshot and subsequent events."""

        diagnostics_enabled = generation_event_broker.diagnostics_enabled

        if diagnostics_enabled:
            stream_started_at = datetime.now(timezone.utc)
            yielded_by_type: dict[str, int] = {}
            purposes: dict[str, int] = {}
            keepalive_count = 0

        queue = generation_event_broker.subscribe(
            data_model_id=data_model_id,
            job_id=job_id,
        )

        try:
            # Refresh after subscription so events published during this
            # lookup remain queued and cannot be lost before streaming.
            current_job = generation_service.get_job(
                data_model_id=data_model_id,
                job_id=job_id,
            )

            if current_job is None or current_job.data_model_id != data_model_id:
                return

            snapshot_data = current_job.model_dump_json()

            if diagnostics_enabled:
                yielded_by_type["JOB_SNAPSHOT"] = (
                    yielded_by_type.get("JOB_SNAPSHOT", 0) + 1
                )
                purpose = _sse_event_purpose("JOB_SNAPSHOT", {})
                purposes[purpose] = purposes.get(purpose, 0) + 1

            yield (
                "event: JOB_SNAPSHOT\n"
                f"data: {snapshot_data}\n\n"
            )

            if current_job.status in {
                "COMPLETED",
                "PARTIALLY_COMPLETED",
                "FAILED",
                "PAUSED",
                "CANCELLED",
            }:
                return

            while True:
                try:
                    event = await asyncio.wait_for(
                        queue.get(),
                        timeout=15.0,
                    )
                except asyncio.TimeoutError:
                    if diagnostics_enabled:
                        keepalive_count += 1

                    yield ": keepalive\n\n"
                    continue

                if diagnostics_enabled:
                    event_type = event.event_type
                    yielded_by_type[event_type] = (
                        yielded_by_type.get(event_type, 0) + 1
                    )
                    purpose = _sse_event_purpose(event_type, event.data)
                    purposes[purpose] = purposes.get(purpose, 0) + 1

                yield (
                    f"event: {event.event_type}\n"
                    f"data: {json.dumps(event.data)}\n\n"
                )

                if event.event_type in {
                    "GENERATION_COMPLETED",
                    "GENERATION_FAILED",
                    "GENERATION_CANCELLED",
                    "GENERATION_PAUSED",
                }:
                    return
        finally:
            generation_event_broker.unsubscribe(
                data_model_id=data_model_id,
                job_id=job_id,
                queue=queue,
            )

            if diagnostics_enabled:
                stream_ended_at = datetime.now(timezone.utc)
                yielded_summary = ", ".join(
                    f"{event_type}={count}"
                    for event_type, count in sorted(yielded_by_type.items())
                ) or "none"
                purpose_summary = ", ".join(
                    f"{purpose}={count}"
                    for purpose, count in sorted(purposes.items())
                ) or "none"
                logger.info(
                    "SSE stream summary "
                    "data_model_id=%s job_id=%s "
                    "started_at=%s ended_at=%s "
                    "yielded_frames={%s} purposes={%s} keepalives=%d",
                    data_model_id,
                    job_id,
                    stream_started_at.isoformat(),
                    stream_ended_at.isoformat(),
                    yielded_summary,
                    purpose_summary,
                    keepalive_count,
                )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/artifacts",
    response_model=list[GenerationArtifactResponse],
    status_code=status.HTTP_200_OK,
)
async def list_generation_artifacts(
    data_model_id: str,
    job_id: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> list[GenerationArtifactResponse]:
    """List consolidated CSV artifacts for a generation job."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(data_model_id=data_model_id, job_id=job_id)

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    artifacts: list[GenerationArtifactResponse] = []

    for entity in job.entities:
        path = artifact_writer.get_entity_csv_path(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity.entity_name,
        )

        if not path.is_file():
            continue

        artifacts.append(
            GenerationArtifactResponse(
                entity_name=entity.entity_name,
                filename=path.name,
                rows=_count_csv_data_rows(path),
                size_bytes=path.stat().st_size,
            )
        )

    return artifacts


@router.get(
    "/{data_model_id}/generation/{job_id}/artifacts/{entity_name}/preview",
    response_model=GenerationArtifactPreviewResponse,
    status_code=status.HTTP_200_OK,
)
async def preview_generation_artifact(
    data_model_id: str,
    job_id: str,
    entity_name: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationArtifactPreviewResponse:
    """Return a small preview of one generated CSV artifact."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(data_model_id=data_model_id, job_id=job_id)

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    try:
        path = artifact_writer.get_entity_csv_path(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    _ensure_job_contains_artifact_entity(job, entity_name)

    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generated artifact not found.",
        )

    preview_limit = 10
    rows: list[dict[str, object]] = []
    columns: list[str] = []
    total_rows = 0

    with path.open(
        "r",
        newline="",
        encoding="utf-8",
    ) as file:
        reader = DictReader(file)
        columns = reader.fieldnames or []

        for row in reader:
            total_rows += 1

            if len(rows) < preview_limit:
                rows.append(dict(row))

    return GenerationArtifactPreviewResponse(
        entity_name=entity_name,
        filename=path.name,
        columns=columns,
        rows=rows,
        total_rows=total_rows,
        preview_rows=len(rows),
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/artifacts/{entity_name}/data",
    response_model=GenerationArtifactPageResponse,
    status_code=status.HTTP_200_OK,
)
async def get_generation_artifact_data(
    data_model_id: str,
    job_id: str,
    entity_name: str,
    offset: int = 0,
    limit: int = 100,
    search: str = "",
    user: AuthUser = Depends(get_authenticated_user),
) -> GenerationArtifactPageResponse:
    """Return a bounded page of rows from one generated CSV artifact."""

    if offset < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="offset must be zero or greater.",
        )

    if limit < 1 or limit > 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="limit must be between 1 and 200.",
        )

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    try:
        path = artifact_writer.get_entity_csv_path(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    _ensure_job_contains_artifact_entity(job, entity_name)

    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generated artifact not found.",
        )

    normalized_search = search.strip().casefold()
    rows: list[dict[str, object]] = []
    columns: list[str] = []
    matching_rows = 0
    page_end = offset + limit

    entity_progress = next(
        (
            entity
            for entity in job.entities
            if entity.entity_name == entity_name
        ),
        None,
    )

    with path.open("r", newline="", encoding="utf-8") as file:
        reader = DictReader(file)
        columns = reader.fieldnames or []

        for row in reader:
            if normalized_search and not any(
                normalized_search in str(value or "").casefold()
                for value in row.values()
            ):
                continue

            if normalized_search:
                if offset <= matching_rows < page_end:
                    rows.append(dict(row))
                matching_rows += 1
                continue

            if offset <= matching_rows < page_end:
                rows.append(dict(row))

            matching_rows += 1

            if matching_rows >= page_end:
                break

    total_rows = (
        matching_rows
        if normalized_search
        else (
            entity_progress.generated_rows
            if entity_progress is not None
            else matching_rows
        )
    )

    return GenerationArtifactPageResponse(
        entity_name=entity_name,
        filename=path.name,
        columns=columns,
        rows=rows,
        total_rows=total_rows,
        offset=offset,
        limit=limit,
        search=normalized_search,
    )


@router.get(
    "/{data_model_id}/generation/{job_id}/artifacts/{entity_name}/download",
    status_code=status.HTTP_200_OK,
)
async def download_generation_artifact(
    data_model_id: str,
    job_id: str,
    entity_name: str,
    user: AuthUser = Depends(get_authenticated_user),
) -> FileResponse:
    """Download one generated CSV artifact."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    job = generation_service.get_job(data_model_id=data_model_id, job_id=job_id)

    if job is None or job.data_model_id != data_model_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    try:
        path = artifact_writer.get_entity_csv_path(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    _ensure_job_contains_artifact_entity(job, entity_name)

    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generated artifact not found.",
        )

    data_model = data_model_repository.get_by_id_any(data_model_id)
    if data_model is not None:
        activity_service.record(
            owner_user_id=data_model.owner_user_id,
            actor_user_id=user.user_id,
            activity_type=ActivityType.DATASET_EXPORTED,
            title="Dataset exported",
            description=(
                f"Exported generated dataset '{path.name}' "
                f"for data model '{data_model.name}'"
            ),
            data_model_id=data_model_id,
            job_id=job_id,
            metadata={
                "entity_name": entity_name,
                "filename": path.name,
                "format": "csv",
            },
        )

    return FileResponse(
        path=path,
        media_type="text/csv",
        filename=path.name,
    )


@router.post(
    "/{data_model_id}/generation/{job_id}/pause",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_200_OK,
)
async def pause_generation_job(
    data_model_id: str,
    job_id: str,
    current_user: AuthUser = Depends(get_authenticated_user),
) -> GenerationJobResponse:
    """Request a cooperative pause at the next committed chunk boundary."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=current_user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        return generation_service.pause_job(
            data_model_id=data_model_id,
            job_id=job_id,
        )
    except ValueError as exc:
        code = (
            status.HTTP_404_NOT_FOUND
            if str(exc) == "Generation job not found."
            else status.HTTP_409_CONFLICT
        )
        raise HTTPException(status_code=code, detail=str(exc)) from exc


@router.post(
    "/{data_model_id}/generation/{job_id}/cancel",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_200_OK,
)
async def cancel_generation_job(
    data_model_id: str,
    job_id: str,
    current_user: AuthUser = Depends(get_authenticated_user),
) -> GenerationJobResponse:
    """Request cooperative cancellation at the next committed chunk boundary."""

    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=current_user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    try:
        return generation_service.cancel_job(
            data_model_id=data_model_id,
            job_id=job_id,
        )
    except ValueError as exc:
        code = (
            status.HTTP_404_NOT_FOUND
            if str(exc) == "Generation job not found."
            else status.HTTP_409_CONFLICT
        )
        raise HTTPException(status_code=code, detail=str(exc)) from exc


@router.post(
    "/{data_model_id}/generation/{job_id}/start",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_200_OK,
)
async def start_generation_job(
    data_model_id: str,
    job_id: str,
    background_tasks: BackgroundTasks,
    current_user: AuthUser = Depends(get_authenticated_user),
) -> GenerationJobResponse:
    if not data_model_access_service.can_generate(
        data_model_id=data_model_id,
        user_id=current_user.user_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    previous_job = generation_service.get_job(
        data_model_id=data_model_id,
        job_id=job_id,
    )
    previous_status = previous_job.status if previous_job is not None else None

    try:
        job = generation_service.start_job(
            data_model_id=data_model_id,
            job_id=job_id,
        )
    except SpecificationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.result,
        ) from exc
    except FileLockTimeout as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Generation job is already being prepared or executed. "
                "Please try again."
            ),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found.",
        )

    if job.status in {
        GenerationJobStatus.PREPARING,
        GenerationJobStatus.RUNNING,
    }:
        if not job.attempt_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Generation job has no execution attempt ID.",
            )
        if previous_status in {
            GenerationJobStatus.CREATED,
            GenerationJobStatus.INTERRUPTED,
            GenerationJobStatus.FAILED,
            GenerationJobStatus.PARTIALLY_COMPLETED,
            GenerationJobStatus.PAUSED,
            GenerationJobStatus.CANCELLED,
        }:
            data_model = data_model_repository.get_by_id_any(data_model_id)
            if data_model is not None:
                activity_service.record(
                    owner_user_id=data_model.owner_user_id,
                    actor_user_id=current_user.user_id,
                    activity_type=ActivityType.GENERATION_STARTED,
                    title="Generation started",
                    description=(
                        f"Started generation for data model '{data_model.name}'"
                    ),
                    data_model_id=data_model_id,
                    job_id=job.job_id,
                    metadata={
                        "status": job.status.value,
                        "requested_rows": job.total_target_rows,
                        "resumed": (
                            previous_status
                            in {
                                GenerationJobStatus.INTERRUPTED,
                                GenerationJobStatus.FAILED,
                                GenerationJobStatus.PARTIALLY_COMPLETED,
                                GenerationJobStatus.PAUSED,
                                GenerationJobStatus.CANCELLED,
                            }
                        ),
                    },
                )

        background_tasks.add_task(
            _execute_generation_job_and_record_activity,
            data_model_id,
            job_id,
            job.attempt_id,
            current_user.user_id,
        )
    elif job.status == GenerationJobStatus.FAILED:
        data_model = data_model_repository.get_by_id_any(data_model_id)
        if data_model is not None:
            activity_service.record(
                owner_user_id=data_model.owner_user_id,
                actor_user_id=current_user.user_id,
                activity_type=ActivityType.GENERATION_FAILED,
                title="Generation failed",
                description=(
                    f"Generation for data model '{data_model.name}' failed "
                    f"before execution: {job.error or 'Unknown error'}"
                ),
                data_model_id=data_model_id,
                job_id=job.job_id,
                metadata={
                    "status": job.status.value,
                    "requested_rows": job.total_target_rows,
                    "generated_rows": job.total_generated_rows,
                    "error": job.error,
                },
            )

    return job

