"""AI API

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose authenticated FORGE AI capabilities and Model Studio proposal APIs.

Responsibilities:
-----------------
- Provide API endpoints for AI capabilities, proposals, and prompt refinement.
- Coordinate AI proposal generation and semantic preview workflows.
- Persist proposal results and record related workspace activity."""

from fastapi import APIRouter, Depends, HTTPException, status
from uuid import uuid4

from pydantic import BaseModel

from app.core.authentication_dependency import get_authenticated_user
from app.interfaces.auth_user import AuthUser

from app.models.ai_capability_model import AICapabilityModel
from app.models.ai_data_model_proposal_activity_request_model import (
    AIDataModelProposalActivityRequestModel,
)
from app.models.ai_proposal_activity_request_model import (
    AIProposalActivityRequestModel,
)
from app.models.ai_constraint_proposal_model import (
    AIConstraintProposalRequestModel,
    AIConstraintProposalResponseModel,
)
from app.models.ai_foreign_key_proposal_model import (
    AIForeignKeyProposalRequestModel,
    AIForeignKeyProposalResponseModel,
)
from app.models.ai_field_proposal_model import (
    AIFieldProposalRequestModel,
    AIFieldProposalResponseModel,
)
from app.models.ai_entity_proposal_model import (
    AIEntityProposalModel,
    AIEntityProposalRequestModel,
)
from app.models.ai_identity_proposal_model import (
    AIIdentityProposalRequestModel,
    AIIdentityProposalResponseModel,
)
from app.models.ai_relationship_proposal_model import (
    AIRelationshipProposalRequestModel,
    AIRelationshipProposalResponseModel,
)
from app.models.ai_data_model_proposal_model import (
    AIDataModelProposalModel,
    AIDataModelSuggestionRequestModel,
)
from app.models.ai_whole_specification_proposal_model import (
    AIWholeSpecificationProposalRequestModel,
    AIWholeSpecificationProposalResponseModel,
)
from app.models.ai_prompt_refinement_model import (
    AIPromptRefinementRequestModel,
    AIPromptRefinementResponseModel,
    AIPromptRefinementQuestionModel,
)
from app.models.ai_semantic_preview_model import (
    AISemanticPreviewModel,
    AISemanticPreviewRequestModel,
)
from app.repositories.json_specification_repository import (
    FORGE_VERSION,
    FORGE_VOCABULARY_VERSION,
)
from app.constants.activity import ActivityType

from . import dependencies

from .activities import (
    router as activities_router,
    _persist_model_studio_proposal,
    _record_ai_proposal_activity,
    record_ai_proposal_activity,
    record_data_model_proposal_activity,
)

from .proposals import (
    router as proposals_router,
    propose_entity,
    propose_identity,
    propose_relationship,
    propose_foreign_key,
)
from .field_constraint_proposals import (
    router as field_constraint_proposals_router,
    propose_constraint,
    propose_field,
)

from .data_model import router as data_model_router, suggest_data_model

from .capabilities import router as capabilities_router, get_ai_capabilities

from .semantic import router as semantic_router, preview_semantic_values

from .refinement import router as refinement_router, refine_specification_prompt

from .specification import router as specification_router, propose_whole_specification

router = APIRouter(
    prefix="/ai",
    tags=["AI"],
    dependencies=[Depends(get_authenticated_user)],
)

router.include_router(specification_router)

router.include_router(refinement_router)

router.include_router(semantic_router)

router.include_router(capabilities_router)

router.include_router(data_model_router)

router.include_router(proposals_router)
router.include_router(field_constraint_proposals_router)

router.include_router(activities_router)
