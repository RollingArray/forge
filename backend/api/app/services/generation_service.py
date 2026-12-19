"""
File: generation_service.py
Generation Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinates generation planning, readiness, execution, and lifecycle management.

Responsibilities:
-----------------
- Prepare and validate generation plans and job configuration.
- Coordinate generation workers, checkpoints, and persisted job state.
- Manage pause, resume, cancellation, recovery, and generation events.
"""

from app.services.generation_service_checkpoint_validation import GenerationServiceCheckpointValidationMixin
from app.services.generation_service_result_projection import project_generation_entities
from app.services.generation_service_checkpoint_projection import GenerationServiceCheckpointProjectionMixin
import logging
import os
import re
import time
from pathlib import Path
from threading import Lock
from uuid import uuid4


from app.services.generation_execution_lease import generation_execution_lease


from app.models.generation_model import GenerationJobResponse, GenerationJobStatus, GenerationJobRecord
from app.services.ai_service import AIService
from app.services.ai_generation_configuration_service import AIGenerationConfigurationService
from app.services.generation_planner import GenerationPlanner
from app.services.generation.run_service import GenerationRunService
from app.services.generation_checkpoint_store import GenerationCheckpointStore
from app.services.generation_job_store import GenerationJobStore
from app.services.generation_input_snapshot_store import GenerationInputSnapshotStore
from app.services.generation_job_control_store import GenerationJobControlRequest, GenerationJobControlStore
from app.services.generation_job_transition import (
    generation_job_transition_lock,
)
from app.services.generation_quality_store import GenerationQualityStore
from app.services.generation_validation_store import GenerationValidationStore
from app.services.generation_event_broker import GenerationEventBroker, SSE_DIAGNOSTICS_ENABLED
from app.services.generation_log_store import GenerationLogStore
from app.services.specification_service import SpecificationService
from app.services.specification_validation_service import SpecificationValidationService


logger = logging.getLogger(__name__)


_GENERATION_E2E_GATE_TIMEOUT_SECONDS = 60.0


def _wait_for_generation_e2e_gate(
    data_model_id: str,
    job_id: str,
    chunk_number: int,
) -> None:
    """Wait at an explicitly requested local E2E generation boundary."""
    gate_root = os.environ.get("FORGE_E2E_GENERATION_GATE_DIR")
    if not gate_root:
        return

    for component in (data_model_id, job_id):
        if (
            component in {".", ".."}
            or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", component) is None
        ):
            raise ValueError("Invalid generation E2E gate path component.")

    gate_directory = Path(gate_root) / data_model_id / job_id
    wait_marker = gate_directory / f"chunk-{chunk_number}.wait"
    if not wait_marker.is_file():
        return

    reached_marker = gate_directory / f"chunk-{chunk_number}.reached"
    release_marker = gate_directory / f"chunk-{chunk_number}.release"

    reached_marker.touch(exist_ok=True)
    deadline = time.monotonic() + _GENERATION_E2E_GATE_TIMEOUT_SECONDS

    while not release_marker.is_file():
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(
                "Timed out waiting for the generation E2E gate release "
                f"for {data_model_id}/{job_id}, chunk {chunk_number}."
            )
        time.sleep(min(0.05, remaining))


class GenerationControlStop(Exception):
    """Signal an intentional stop at a committed chunk boundary."""

    def __init__(self, status: GenerationJobStatus) -> None:
        if status not in {
            GenerationJobStatus.PAUSED,
            GenerationJobStatus.CANCELLED,
        }:
            raise ValueError("Invalid generation control-stop status.")
        self.status = status
        super().__init__(status.value)


from app.services.generation_service_readiness import GenerationServiceReadinessMixin
from app.services.generation_service_terminal_events import GenerationServiceTerminalEventsMixin
from app.services.generation_service_job_controls import GenerationServiceJobControlsMixin
from app.services.generation_service_terminal_events import _format_sse_event_counts
from app.services.generation_service_creation import GenerationServiceCreationMixin
from app.services.generation_service_recovery import GenerationServiceRecoveryMixin
from app.services.generation_service_resume_reconciliation import GenerationServiceResumeReconciliationMixin
from app.services.generation_service_start_recovery import GenerationServiceStartRecoveryMixin
from app.services.generation_service_start import GenerationServiceStartMixin
from app.services.generation_service_execution import GenerationServiceExecutionMixin
from app.services.generation_service_execution_finalization import GenerationServiceExecutionFinalizationMixin
from app.services.generation_service_recovery_controls import GenerationServiceRecoveryControlsMixin

from app.services.generation_service_job_queries import GenerationServiceJobQueriesMixin


from app.services.generation_service_execution_orchestration import GenerationServiceExecutionOrchestrationMixin


from app.services.generation_service_ai_factory import GenerationServiceAIFactoryMixin

from app.services.generation_service_initialization import initialize_generation_service
from app.services.generation_service_job_start import GenerationServiceJobStartMixin

class GenerationService(GenerationServiceJobStartMixin, GenerationServiceAIFactoryMixin, GenerationServiceExecutionOrchestrationMixin, GenerationServiceJobQueriesMixin, GenerationServiceJobControlsMixin, GenerationServiceTerminalEventsMixin, GenerationServiceCreationMixin, GenerationServiceReadinessMixin, GenerationServiceCheckpointProjectionMixin, GenerationServiceCheckpointValidationMixin, GenerationServiceRecoveryMixin, GenerationServiceRecoveryControlsMixin, GenerationServiceResumeReconciliationMixin, GenerationServiceStartRecoveryMixin, GenerationServiceStartMixin, GenerationServiceExecutionMixin, GenerationServiceExecutionFinalizationMixin):
    """Provide generation planning and readiness information."""

    def recover_interrupted_jobs(self) -> int:
        """Recover interrupted jobs using the service-level lease seam."""
        return GenerationServiceRecoveryMixin.recover_interrupted_jobs(
            self,
            _execution_lease=generation_execution_lease,
        )

    def __init__(self, specification_service: SpecificationService | None=None, generation_planner: GenerationPlanner | None=None, generation_run_service: GenerationRunService | None=None, ai_service: AIService | None=None, ai_generation_configuration_service: AIGenerationConfigurationService | None=None, checkpoint_store: GenerationCheckpointStore | None=None, event_broker: GenerationEventBroker | None=None, generation_log_store: GenerationLogStore | None=None, specification_validation_service: SpecificationValidationService | None=None, input_snapshot_store: GenerationInputSnapshotStore | None=None) -> None:
        initialize_generation_service(self, locals(), globals())


    def _get_job_ai_service(self, job: GenerationJobRecord) -> AIService | None:
        """Build an isolated AI service from this job's immutable snapshot."""
        return GenerationServiceAIFactoryMixin._get_job_ai_service(self, job)

    def create_job(
        self,
        data_model_id: str,
        user_id: str,
    ) -> GenerationJobResponse | None:
        """Create a generation job without executing it."""
        return self._create_job(
            data_model_id=data_model_id,
            user_id=user_id,
            _uuid_factory=uuid4,
        )


    def _publish_terminal_event(
        self,
        job: GenerationJobResponse,
    ) -> None:
        """Publish the existing terminal event for any completed job outcome."""
        return self._publish_terminal_event_impl(job)


    def start_job(
        self,
        data_model_id: str,
        job_id: str,
    ) -> GenerationJobResponse | None:
        """Prepare a generation job while holding its execution lease."""
        return GenerationServiceJobStartMixin.start_job(
            self,
            data_model_id=data_model_id,
            job_id=job_id,
            _service_file=__file__,
            _execution_lease=generation_execution_lease,
            _uuid_factory=uuid4,
        )


    def execute_job(
        self,
        data_model_id: str,
        job_id: str,
        attempt_id: str | None = None,
    ) -> None:
        """Execute the exact attempt persisted by the scheduler."""
        return self._execute_job_lifecycle(
            data_model_id=data_model_id,
            job_id=job_id,
            attempt_id=attempt_id,
            _execution_lease=generation_execution_lease,
        )


    def _execute_job_reserved(
        self,
        *,
        data_model_id: str,
        job_id: str,
    ) -> None:
        """Run generation using the reservation acquired by start_job."""
        return GenerationServiceExecutionOrchestrationMixin._execute_job_reserved_impl(
            self,
            data_model_id=data_model_id,
            job_id=job_id,
            _run_service_factory=GenerationRunService,
            _wait_for_e2e_gate=_wait_for_generation_e2e_gate,
            _control_stop_type=GenerationControlStop,
            _format_sse_event_counts=_format_sse_event_counts,
            _logger=logger,
            _project_generation_entities=project_generation_entities,
        )

    def _request_job_control(
        self,
        *,
        data_model_id: str,
        job_id: str,
        control_request: GenerationJobControlRequest,
    ) -> GenerationJobResponse:
        """Persist a control request using the service-level lock seam."""
        return self._request_job_control_impl(
            data_model_id=data_model_id,
            job_id=job_id,
            control_request=control_request,
            _transition_lock_factory=generation_job_transition_lock,
        )
