"""
File: dependencies.py
Title: AI API Dependencies

Author:
-------
Ranjoy Sen

Purpose:
--------
Centralize shared runtime services used by AI API endpoints.

Responsibilities:
-----------------
- Construct AI provider and service dependencies.
- Provide shared data model access and repository services.
- Provide proposal activity recording services.
- Centralize specification validation for AI proposals.
"""

from app.core.ai_settings import load_ai_configuration
from app.repositories.json_ai_proposal_repository import JsonAIProposalRepository
from app.repositories.json_data_model_repository import JsonDataModelRepository
from app.services.activity.activity_service import ActivityService
from app.services.ai.service import AIService
from app.services.data_model.data_model_access_service import DataModelAccessService
from app.services.ollama.provider import OllamaAIProvider
from app.services.specification.validation.service import SpecificationValidationService


data_model_access_service = DataModelAccessService()
activity_service = ActivityService()
data_model_repository = JsonDataModelRepository()
ai_proposal_repository = JsonAIProposalRepository()

_ai_service = AIService(
    provider=OllamaAIProvider(
        configuration=load_ai_configuration(),
    ),
)
_specification_validation_service = SpecificationValidationService()
