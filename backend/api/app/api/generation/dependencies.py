"""
File: dependencies.py
Title: Generation API Runtime Dependencies

Author:
-------
Ranjoy Sen

Purpose:
--------
Own the shared runtime service instances used by generation API endpoints.

Responsibilities:
-----------------
- Construct the AI provider and generation service.
- Own shared access, activity, repository, and artifact services.
- Own generation event and checkpoint infrastructure.
- Construct independent validation and quality analysis stores.
- Preserve shared object relationships across the generation runtime.
"""

from app.repositories.json_data_model_repository import JsonDataModelRepository
from app.services.activity.activity_service import ActivityService
from app.services.ai.service import AIService
from app.services.ai.generation_configuration_service import (
    AIGenerationConfigurationService,
)
from app.services.data_model.data_model_access_service import DataModelAccessService
from app.services.generation.orchestration.service import GenerationService
from app.services.generation.events.event_broker import (
    GenerationEventBroker,
    SSE_DIAGNOSTICS_ENABLED,
)
from app.services.generation.persistence.checkpoint_store import (
    GenerationCheckpointStore,
)
from app.services.generation.analysis.status_store import (
    GenerationAnalysisStatusStore,
)
from app.services.generation.analysis.event_broker import (
    GenerationAnalysisEventBroker,
)
from app.services.generation.analysis.coordinator import (
    GenerationAnalysisCoordinator,
)
from app.services.generation.analysis.validation_service import (
    GenerationValidationAnalysisService,
)
from app.services.generation.analysis.quality_service import (
    GenerationQualityAnalysisService,
)
from app.services.generation.persistence.validation_store import (
    GenerationValidationStore,
)
from app.services.generation.persistence.quality_store import (
    GenerationQualityStore,
)
from app.services.generation.artifacts.writer import GenerationArtifactWriter
from app.services.ollama.provider import OllamaAIProvider
from app.core.ai_settings import load_ai_configuration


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
