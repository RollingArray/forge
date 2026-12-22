"""
File: test_generation_analysis_readiness_service.py
Generation Analysis Readiness Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies readiness checks before independent post-generation analysis.

Responsibilities:
-----------------
- Test completed-job and immutable-snapshot requirements.
- Verify committed entity and consolidated artifact evidence.
- Check rejection of incomplete or non-completed generation jobs.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.models.generation_model import GenerationJobStatus
from app.models.generation_persistence import GenerationFinalizationStatus
from app.services.generation.analysis.readiness_service import (
    GenerationAnalysisNotReadyError,
    GenerationAnalysisReadinessService,
)
from app.services.generation.persistence.checkpoint_store import compute_specification_hash


SPECIFICATION = {
    "generation": {"seed": 42},
    "entities": [],
}


def build_service(status=GenerationJobStatus.COMPLETED):
    specification_hash = compute_specification_hash(SPECIFICATION)

    job = SimpleNamespace(
        data_model_id="model-1",
        job_id="job-1",
        status=status,
        attempt_id="attempt-1",
        total_target_rows=10,
        entities=[
            SimpleNamespace(
                entity_name="Part",
                target_rows=10,
                chunk_size=1000,
            )
        ],
    )

    output = SimpleNamespace(path="Part.csv", size_bytes=100, sha256="a" * 64)
    chunk_artifact = SimpleNamespace(
        path="chunks/part-1.csv",
        size_bytes=50,
        sha256="b" * 64,
    )

    entity_checkpoint = SimpleNamespace(
        target_rows=10,
        chunks=[
            SimpleNamespace(artifact=chunk_artifact),
        ],
        finalization=SimpleNamespace(
            status=GenerationFinalizationStatus.COMMITTED,
            output=output,
        ),
    )

    manifest = SimpleNamespace(
        chunk_size=1000,
        entities={"Part": entity_checkpoint},
    )

    snapshot = SimpleNamespace(
        data_model_id="model-1",
        job_id="job-1",
        specification=SPECIFICATION,
        specification_hash=specification_hash,
    )

    plan = SimpleNamespace(
        entities=[
            SimpleNamespace(entity_name="Part", target_rows=10),
        ],
    )

    job_store = MagicMock()
    job_store.get.return_value = job

    snapshot_store = MagicMock()
    snapshot_store.get.return_value = snapshot

    checkpoint_store = MagicMock()
    checkpoint_store.get.return_value = manifest

    planner = MagicMock()
    planner.build.return_value = plan

    service = GenerationAnalysisReadinessService(
        job_store=job_store,
        input_snapshot_store=snapshot_store,
        checkpoint_store=checkpoint_store,
        generation_planner=planner,
    )

    return service, checkpoint_store, job


def test_completed_job_with_verified_artifacts_is_ready():
    service, checkpoint_store, job = build_service()

    context = service.require_ready(
        data_model_id="model-1",
        job_id="job-1",
    )

    assert context.job is job
    assert context.snapshot.specification == SPECIFICATION
    assert context.plan.entities[0].entity_name == "Part"

    checkpoint_store.validate_identity.assert_called_once()
    assert checkpoint_store.verify_artifact.call_count == 2


def test_non_completed_job_is_rejected():
    service, checkpoint_store, _ = build_service(
        status=GenerationJobStatus.PARTIALLY_COMPLETED,
    )

    with pytest.raises(GenerationAnalysisNotReadyError):
        service.require_ready(
            data_model_id="model-1",
            job_id="job-1",
        )

    checkpoint_store.get.assert_not_called()


def test_missing_snapshot_is_rejected():
    service, _, _ = build_service()
    service._input_snapshot_store.get.return_value = None

    with pytest.raises(GenerationAnalysisNotReadyError):
        service.require_ready(
            data_model_id="model-1",
            job_id="job-1",
        )


def test_unfinalized_entity_is_rejected():
    service, checkpoint_store, _ = build_service()
    manifest = checkpoint_store.get.return_value
    manifest.entities["Part"].finalization.status = (
        GenerationFinalizationStatus.IN_PROGRESS
    )

    with pytest.raises(GenerationAnalysisNotReadyError):
        service.require_ready(
            data_model_id="model-1",
            job_id="job-1",
        )


def test_missing_consolidated_output_is_rejected():
    service, checkpoint_store, _ = build_service()
    manifest = checkpoint_store.get.return_value
    manifest.entities["Part"].finalization.output = None

    with pytest.raises(GenerationAnalysisNotReadyError):
        service.require_ready(
            data_model_id="model-1",
            job_id="job-1",
        )
