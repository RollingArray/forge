"""Generation Service Initialization

Author:
-------
Ranjoy Sen

Purpose:
--------
Initializes GenerationService dependencies and in-memory coordination state.

Responsibilities:
-----------------
- Initialize service dependencies using the supplied factories.
- Set up in-memory coordination state required by generation services.
- Provide the initialization implementation used by GenerationService."""


def initialize_generation_service(service, arguments, factories):
    """Initialize dependencies and in-memory coordination state."""
    specification_service = arguments["specification_service"]
    specification_validation_service = arguments["specification_validation_service"]
    generation_planner = arguments["generation_planner"]
    input_snapshot_store = arguments["input_snapshot_store"]
    checkpoint_store = arguments["checkpoint_store"]
    event_broker = arguments["event_broker"]
    generation_log_store = arguments["generation_log_store"]

    service._specification_service = (
        specification_service
        if specification_service is not None
        else factories["SpecificationService"]()
    )
    service._specification_validation_service = (
        specification_validation_service
        if specification_validation_service is not None
        else factories["SpecificationValidationService"]()
    )
    service._generation_planner = (
        generation_planner
        if generation_planner is not None
        else factories["GenerationPlanner"]()
    )
    service._generation_run_service = arguments["generation_run_service"]
    service._ai_service = arguments["ai_service"]
    service._ai_generation_configuration_service = (
        arguments["ai_generation_configuration_service"]
    )
    service._job_store = factories["GenerationJobStore"]()
    service._input_snapshot_store = (
        input_snapshot_store
        if input_snapshot_store is not None
        else factories["GenerationInputSnapshotStore"]()
    )
    service._control_store = factories["GenerationJobControlStore"]()
    service._quality_store = factories["GenerationQualityStore"]()
    service._validation_store = factories["GenerationValidationStore"]()
    service._checkpoint_store = (
        checkpoint_store
        if checkpoint_store is not None
        else factories["GenerationCheckpointStore"]()
    )
    service._event_broker = (
        event_broker
        if event_broker is not None
        else factories["GenerationEventBroker"](
            diagnostics_enabled=factories["SSE_DIAGNOSTICS_ENABLED"],
        )
    )
    service._generation_log_store = (
        generation_log_store
        if generation_log_store is not None
        else factories["GenerationLogStore"]()
    )
    service._jobs = {}
    service._active_workers = set()
    service._worker_lock = factories["Lock"]()
