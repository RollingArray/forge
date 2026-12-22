"""Generation Job Creation

Author:
-------
Ranjoy Sen

Purpose:
--------
Creates generation job records and persists their initial state.

Responsibilities:
-----------------
- Build generation job records from the supplied specification.
- Initialize entity progress and job status information.
- Create the input snapshot and specification integrity hash.
- Persist the initial generation job state."""

from datetime import datetime, timezone
from math import ceil

from app.constants.generation import DEFAULT_GENERATION_CHUNK_SIZE
from app.models.generation_model import (
    GenerationEntityProgress,
    GenerationJobRecord,
    GenerationJobResponse,
    GenerationJobStatus,
)
from app.models.generation_persistence import GenerationJobInputSnapshot
from app.services.generation.persistence.checkpoint_store import compute_specification_hash


class GenerationServiceCreationMixin:
    """Create generation jobs and persist their initial state."""

    def _create_job(
        self,
        data_model_id: str,
        user_id: str,
        *,
        _uuid_factory,
    ) -> GenerationJobResponse | None:
        """Create a generation job without executing it."""

        specification = self._specification_service.get_specification(
            data_model_id=data_model_id,
        )

        if specification is None:
            return None

        self._validate_specification(specification)

        plan = self._generation_planner.build(
            specification=specification,
        )

        entity_plans = {
            entity_plan.entity_name: entity_plan for entity_plan in plan.entities
        }

        now = datetime.now(timezone.utc)
        job_id = _uuid_factory().hex.upper()

        chunk_size = DEFAULT_GENERATION_CHUNK_SIZE

        entities = [
            GenerationEntityProgress(
                entity_name=entity_name,
                target_rows=entity_plans[entity_name].target_rows,
                chunk_size=chunk_size,
                total_chunks=(
                    ceil(entity_plans[entity_name].target_rows / chunk_size)
                    if entity_plans[entity_name].target_rows > 0
                    else 0
                ),
            )
            for entity_name in plan.generation_order
        ]

        ai_configuration_snapshot = (
            self._ai_generation_configuration_service.resolve_configuration(data_model_id)
            if self._ai_generation_configuration_service is not None
            else None
        )

        job = GenerationJobRecord(
            data_model_id=data_model_id,
            ai_generation_configuration=ai_configuration_snapshot,
            job_id=job_id,
            status=GenerationJobStatus.CREATED,
            created_at=now,
            total_target_rows=sum(entity.target_rows for entity in entities),
            total_generated_rows=0,
            progress=0.0,
            entities=entities,
        )

        input_snapshot = GenerationJobInputSnapshot(
            data_model_id=data_model_id,
            job_id=job_id,
            specification=specification,
            specification_hash=compute_specification_hash(specification),
            created_at=now,
        )
        self._input_snapshot_store.initialize(input_snapshot)

        self._jobs[job_id] = job
        self._job_store.save(job)

        self._generation_log_store.create(
            data_model_id=data_model_id,
            job_id=job_id,
            user_id=user_id,
        )

        return job
