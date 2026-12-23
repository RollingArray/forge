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

from fastapi import APIRouter
from app.core.authentication_dependency import get_authenticated_user

from .execution import _execute_generation_job_and_record_activity

from .jobs import (
    router as jobs_router,
    get_generation_readiness,
    create_generation_job,
    list_generation_jobs,
    get_generation_job,
    start_generation_job,
)

from .queries import (
    router as queries_router,
    get_generation_execution_summary,
    get_generation_validation,
    get_generation_validation_summary,
)

from .quality_queries import (
    router as quality_queries_router,
    get_generation_quality,
    get_generation_quality_summary,
)

from .analysis import (
    router as analysis_router,
    _require_analysis_job,
    _analysis_status_response_from_record,
    _analysis_status_response,
    _queue_generation_analysis,
    run_generation_validation,
    get_generation_validation_status,
    run_generation_quality,
    get_generation_quality_status,
)

from .analysis_events import (
    router as analysis_events_router,
    stream_generation_analysis_events,
)

from .events import (
    router as events_router,
    _sse_event_purpose,
    stream_generation_events,
)

from .artifacts import (
    router as artifacts_router,
    _count_csv_data_rows,
    _ensure_job_contains_artifact_entity,
    list_generation_artifacts,
    preview_generation_artifact,
    download_generation_artifact,
)

from .artifact_data import (
    router as artifact_data_router,
    get_generation_artifact_data,
)

from .logs import (
    router as logs_router,
    get_generation_log,
    get_generation_checkpoint,
)

from .controls import (
    router as controls_router,
    pause_generation_job,
    cancel_generation_job,
)

from . import dependencies

from .dependencies import (
    ai_service,
    ai_generation_configuration_service,
    generation_event_broker,
    generation_service,
    data_model_access_service,
    activity_service,
    data_model_repository,
    artifact_writer,
    checkpoint_store,
    generation_analysis_status_store,
    generation_analysis_event_broker,
    generation_validation_store,
    generation_quality_store,
    generation_analysis_coordinator,
)


router = APIRouter(
    prefix="/data-models",
    tags=["Generation"],
)

router.include_router(jobs_router)
router.include_router(queries_router)
router.include_router(quality_queries_router)
router.include_router(analysis_router)
router.include_router(analysis_events_router)
router.include_router(events_router)
router.include_router(artifacts_router)
router.include_router(artifact_data_router)
router.include_router(logs_router)
router.include_router(controls_router)
