"""
File: generation_analysis_readiness_service.py
Generation Analysis Readiness Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Determines whether a completed generation job is ready for independent post-generation analysis.

Responsibilities:
-----------------
- Load the job and its immutable input snapshot.
- Verify completed lifecycle state and committed artifact evidence.
- Build the generation plan and provide a validated analysis context.
"""

from dataclasses import dataclass
from typing import Any

from app.constants.generation import GENERATION_ALGORITHM_VERSION
from app.models.generation_model import GenerationJobStatus
from app.models.generation_persistence import GenerationFinalizationStatus
from app.services.generation.persistence.checkpoint_store import (
    GenerationCheckpointStore,
    compute_specification_hash,
)
from app.services.generation.persistence.input_snapshot_store import (
    GenerationInputSnapshotStore,
)
from app.services.generation.persistence.job_store import GenerationJobStore
from app.services.generation.planning.planner import GenerationPlanner


@dataclass(frozen=True)
class GenerationAnalysisContext:
    """Verified immutable inputs and persisted evidence for analysis."""

    job: Any
    snapshot: Any
    manifest: Any
    plan: Any


class GenerationAnalysisNotReadyError(ValueError):
    """Raised when a generation job is not safe for post-generation analysis."""


class GenerationAnalysisReadinessService:
    """Verify that a generation job is complete and its artifacts are intact."""

    def __init__(
        self,
        *,
        job_store: GenerationJobStore | None = None,
        input_snapshot_store: GenerationInputSnapshotStore | None = None,
        checkpoint_store: GenerationCheckpointStore | None = None,
        generation_planner: GenerationPlanner | None = None,
    ) -> None:
        self._job_store = job_store or GenerationJobStore()
        self._input_snapshot_store = (
            input_snapshot_store or GenerationInputSnapshotStore()
        )
        self._checkpoint_store = (
            checkpoint_store or GenerationCheckpointStore()
        )
        self._generation_planner = generation_planner or GenerationPlanner()

    def require_ready(
        self,
        *,
        data_model_id: str,
        job_id: str,
    ) -> GenerationAnalysisContext:
        """Return verified analysis inputs or reject the analysis request."""

        job = self._job_store.get(
            data_model_id=data_model_id,
            job_id=job_id,
        )

        if job is None or job.data_model_id != data_model_id:
            raise GenerationAnalysisNotReadyError(
                f"Generation job '{job_id}' was not found."
            )

        if job.status != GenerationJobStatus.COMPLETED:
            raise GenerationAnalysisNotReadyError(
                "Analysis is available only for fully completed generation jobs."
            )

        snapshot = self._input_snapshot_store.get(
            data_model_id,
            job_id,
        )
        if snapshot is None:
            raise GenerationAnalysisNotReadyError(
                f"Immutable input snapshot is missing for job '{job_id}'."
            )

        if (
            snapshot.data_model_id != data_model_id
            or snapshot.job_id != job_id
        ):
            raise GenerationAnalysisNotReadyError(
                "Input snapshot identity does not match the requested job."
            )

        specification = snapshot.specification
        actual_hash = compute_specification_hash(specification)

        if actual_hash != snapshot.specification_hash:
            raise GenerationAnalysisNotReadyError(
                "Input snapshot specification hash is invalid."
            )

        manifest = self._checkpoint_store.get(
            data_model_id=data_model_id,
            job_id=job_id,
        )
        if manifest is None:
            raise GenerationAnalysisNotReadyError(
                f"Checkpoint is missing for job '{job_id}'."
            )

        if not job.attempt_id:
            raise GenerationAnalysisNotReadyError(
                "Completed generation job has no execution attempt ID."
            )

        seed = (specification.get("generation") or {}).get("seed", 42)

        self._checkpoint_store.validate_identity(
            data_model_id=data_model_id,
            job_id=job_id,
            specification_hash=actual_hash,
            seed=seed,
            chunk_size=manifest.chunk_size,
            algorithm_version=GENERATION_ALGORITHM_VERSION,
            attempt_id=job.attempt_id,
        )

        if any(
            entity.chunk_size != manifest.chunk_size
            for entity in job.entities
        ):
            raise GenerationAnalysisNotReadyError(
                "Persisted job and checkpoint chunk sizes do not match."
            )

        plan = self._generation_planner.build(
            specification=specification,
        )

        plan_targets = {
            entity.entity_name: entity.target_rows
            for entity in plan.entities
        }
        job_targets = {
            entity.entity_name: entity.target_rows
            for entity in job.entities
        }
        manifest_targets = {
            name: entity.target_rows
            for name, entity in manifest.entities.items()
        }

        if len(job_targets) != len(job.entities):
            raise GenerationAnalysisNotReadyError(
                "Persisted job contains duplicate entity names."
            )

        if plan_targets != job_targets:
            raise GenerationAnalysisNotReadyError(
                "Rebuilt generation plan does not match persisted job targets."
            )

        if plan_targets != manifest_targets:
            raise GenerationAnalysisNotReadyError(
                "Generation plan targets do not match checkpoint manifest."
            )

        if job.total_target_rows != sum(plan_targets.values()):
            raise GenerationAnalysisNotReadyError(
                "Persisted job aggregate target rows are inconsistent."
            )

        for entity_name, entity_checkpoint in manifest.entities.items():
            for chunk in entity_checkpoint.chunks:
                self._checkpoint_store.verify_artifact(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    artifact=chunk.artifact,
                )

            finalization = entity_checkpoint.finalization

            if finalization.status != GenerationFinalizationStatus.COMMITTED:
                raise GenerationAnalysisNotReadyError(
                    f"Entity '{entity_name}' has not completed finalization."
                )

            if finalization.output is None:
                raise GenerationAnalysisNotReadyError(
                    f"Entity '{entity_name}' has no consolidated output evidence."
                )

            self._checkpoint_store.verify_artifact(
                data_model_id=data_model_id,
                job_id=job_id,
                artifact=finalization.output,
            )

        return GenerationAnalysisContext(
            job=job,
            snapshot=snapshot,
            manifest=manifest,
            plan=plan,
        )
