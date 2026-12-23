import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api import ai as ai_api
from app.api.ai import dependencies as ai_dependencies
from app.api import specification as specification_api
from app.interfaces.ai_provider import AIWholeSpecificationProposal
from app.interfaces.auth_user import AuthUser
from app.models.ai_whole_specification_proposal_model import (
    AIWholeSpecificationProposalRequestModel,
)
from app.models.specification_model import SpecificationModel
from app.models.specification_entity_model import UpdateEntityIdentityRequest
from app.models.specification_relationship_model import (
    CreateRelationshipRequest,
    DeleteRelationshipRequest,
    UpdateRelationshipRequest,
)
from app.services.specification.validation.errors import SpecificationValidationError


def test_proposal_keeps_propose_status_when_validation_fails(monkeypatch):
    candidate = {"entities": []}
    findings = [{"severity": "ERROR", "message": "At least one entity is required."}]
    proposal = AIWholeSpecificationProposal(
        status="PROPOSE",
        message="Best-effort proposal created.",
        specification=candidate,
        assumptions=["Population was not specified."],
        clarification_questions=[],
        reasoning="Conservative best-effort interpretation.",
    )

    monkeypatch.setattr(
        ai_dependencies,
        "_ai_service",
        SimpleNamespace(propose_whole_specification=lambda **kwargs: proposal),
    )
    monkeypatch.setattr(
        ai_dependencies,
        "_specification_validation_service",
        SimpleNamespace(
            validate=lambda specification: {
                "can_continue": False,
                "findings": findings,
            }
        ),
    )

    response = ai_api.propose_whole_specification(
        request=AIWholeSpecificationProposalRequestModel(
            prompt="Create a product model"
        ),
        user=AuthUser(
            user_id="test-user",
            email="test@example.com",
            display_name="Test User",
        ),
    )

    assert response.status == "PROPOSE"
    assert response.specification == candidate
    assert response.validation["can_continue"] is False
    assert response.validation["findings"] == findings
    assert "needs correction" in response.message


def test_semantically_invalid_specification_can_be_saved(monkeypatch):
    candidate = SpecificationModel(
        version="1.0",
        vocabulary_version="1.0",
        model={},
        generation={},
        entities=[],
        relationships=[],
        foreign_keys=[],
        constraints=[],
        dependencies=[],
        statistical_behavior=[],
        scenarios=[],
    )
    saved_candidate = candidate.model_dump(mode="python")
    save_calls = []
    validation_calls = []

    monkeypatch.setattr(
        specification_api,
        "data_model_access_service",
        SimpleNamespace(can_edit=lambda **kwargs: True),
    )
    monkeypatch.setattr(
        specification_api,
        "specification_validation_service",
        SimpleNamespace(
            validate=lambda specification: validation_calls.append(specification)
        ),
    )
    monkeypatch.setattr(
        specification_api,
        "specification_service",
        SimpleNamespace(
            save_specification=lambda **kwargs: (
                save_calls.append(kwargs) or saved_candidate
            )
        ),
    )
    monkeypatch.setattr(
        specification_api,
        "data_model_repository",
        SimpleNamespace(get_by_id_any=lambda **kwargs: None),
    )

    response = asyncio.run(
        specification_api.save_specification(
            data_model_id="test-model",
            request=candidate,
            user=AuthUser(
                user_id="test-user",
                email="test@example.com",
                display_name="Test User",
            ),
        )
    )

    assert response.version == "1.0"
    assert len(save_calls) == 1
    assert save_calls[0]["data_model_id"] == "test-model"
    assert validation_calls == []

def test_manual_save_records_population_default_assumptions(monkeypatch):
    candidate = SpecificationModel(
        version="1.0",
        vocabulary_version="1.0",
        model={},
        generation={},
        entities=[
            {
                "name": "SUPPLIER",
                "fields": [],
            },
            {
                "name": "PURCHASE_ORDER",
                "fields": [],
                "population": {
                    "count": 250,
                    "scaling": "FIXED",
                },
            },
        ],
        relationships=[],
        foreign_keys=[],
        constraints=[],
        dependencies=[],
        statistical_behavior=[],
        scenarios=[],
    )

    activity_calls = []

    def save_specification(**kwargs):
        specification = kwargs["specification"]
        from app.services.specification.defaults.service import (
            apply_specification_defaults,
        )

        saved, applied = apply_specification_defaults(specification)
        kwargs["default_assumptions"].extend(applied)
        return saved

    monkeypatch.setattr(
        specification_api,
        "data_model_access_service",
        SimpleNamespace(can_edit=lambda **kwargs: True),
    )
    monkeypatch.setattr(
        specification_api,
        "specification_service",
        SimpleNamespace(save_specification=save_specification),
    )
    monkeypatch.setattr(
        specification_api,
        "data_model_repository",
        SimpleNamespace(
            get_by_id_any=lambda **kwargs: SimpleNamespace(
                owner_user_id="test-user",
            )
        ),
    )
    monkeypatch.setattr(
        specification_api,
        "specification_import_repository",
        SimpleNamespace(revision=lambda specification: 1),
    )
    monkeypatch.setattr(
        specification_api,
        "activity_service",
        SimpleNamespace(record=lambda **kwargs: activity_calls.append(kwargs)),
    )

    response = asyncio.run(
        specification_api.save_specification(
            data_model_id="test-model",
            request=candidate,
            user=AuthUser(
                user_id="test-user",
                email="test@example.com",
                display_name="Test User",
            ),
        )
    )

    assert response.entities[0]["population"]["count"] == 100
    assert response.entities[0]["population"]["scaling"] == "SCALABLE"
    assert response.entities[1]["population"]["count"] == 250
    assert response.entities[1]["population"]["scaling"] == "FIXED"
    assert not hasattr(response, "assumptions")

    assert len(activity_calls) == 1
    metadata = activity_calls[0]["metadata"]
    assumptions = metadata["default_assumptions"]
    assert len(assumptions) == 2
    assert any("SUPPLIER" in item and "count = 100" in item for item in assumptions)
    assert any("SUPPLIER" in item and "SCALABLE" in item for item in assumptions)


def test_update_entity_identity_returns_updated_entity(monkeypatch):
    entity = {
        "name": "ORGANIZATION",
        "fields": [{"name": "ORGANIZATION_ID", "type": "IDENTIFIER"}],
        "identity": {"fields": ["ORGANIZATION_ID"]},
    }
    calls = []

    monkeypatch.setattr(
        specification_api,
        "data_model_access_service",
        SimpleNamespace(can_edit=lambda **kwargs: True),
    )
    monkeypatch.setattr(
        specification_api,
        "specification_service",
        SimpleNamespace(
            update_entity_identity=lambda **kwargs: (
                calls.append(kwargs) or entity
            )
        ),
    )

    response = asyncio.run(
        specification_api.update_entity_identity(
            data_model_id="test-model",
            entity_name="ORGANIZATION",
            request=UpdateEntityIdentityRequest(
                fields=["ORGANIZATION_ID"],
            ),
            user=AuthUser(
                user_id="test-user",
                email="test@example.com",
                display_name="Test User",
            ),
        )
    )

    assert response == entity
    assert len(calls) == 1
    assert calls[0]["fields"] == ["ORGANIZATION_ID"]


def test_update_entity_identity_returns_conflict_for_unknown_field(
    monkeypatch,
):
    def reject_unknown_field(**kwargs):
        raise ValueError("Unknown identity field(s): UNKNOWN_ID")

    monkeypatch.setattr(
        specification_api,
        "data_model_access_service",
        SimpleNamespace(can_edit=lambda **kwargs: True),
    )
    monkeypatch.setattr(
        specification_api,
        "specification_service",
        SimpleNamespace(
            update_entity_identity=reject_unknown_field,
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            specification_api.update_entity_identity(
                data_model_id="test-model",
                entity_name="ORGANIZATION",
                request=UpdateEntityIdentityRequest(
                    fields=["UNKNOWN_ID"],
                ),
                user=AuthUser(
                    user_id="test-user",
                    email="test@example.com",
                    display_name="Test User",
                ),
            )
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "Unknown identity field(s): UNKNOWN_ID"


def test_identity_request_rejects_empty_fields():
    with pytest.raises(ValueError):
        UpdateEntityIdentityRequest.model_validate({"fields": []})


def test_identity_request_rejects_duplicate_normalized_fields():
    with pytest.raises(ValueError, match="identity fields must be unique"):
        UpdateEntityIdentityRequest.model_validate({
            "fields": ["ORGANIZATION_ID", " ORGANIZATION_ID "],
        })



def test_create_relationship_returns_structured_validation_error(monkeypatch):
    validation_result = {
        "can_continue": False,
        "errors": 0,
        "unsupported": 1,
        "findings": [
            {
                "code": "UNSUPPORTED_MANY_TO_MANY",
                "severity": "UNSUPPORTED",
                "message": "Explicit junction or association evidence is required.",
            }
        ],
    }

    calls = []

    def reject_relationship(**kwargs):
        calls.append(kwargs)
        raise SpecificationValidationError(validation_result)

    monkeypatch.setattr(
        specification_api,
        "data_model_access_service",
        SimpleNamespace(can_edit=lambda **kwargs: True),
    )
    monkeypatch.setattr(
        specification_api,
        "specification_service",
        SimpleNamespace(create_relationship=reject_relationship),
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            specification_api.create_relationship(
                data_model_id="test-model",
                request=CreateRelationshipRequest(
                    source_entity="Customer",
                    target_entity="Order",
                    type="MANY_TO_MANY",
                ),
                user=AuthUser(
                    user_id="test-user",
                    email="test@example.com",
                    display_name="Test User",
                ),
            )
        )

    assert exc_info.value.status_code == 422
    assert exc_info.value.detail == validation_result
    assert len(calls) == 1


def test_update_relationship_returns_structured_validation_error(monkeypatch):
    validation_result = {
        "can_continue": False,
        "errors": 0,
        "unsupported": 1,
        "findings": [
            {
                "code": "UNSUPPORTED_MANY_TO_MANY",
                "severity": "UNSUPPORTED",
                "message": "Explicit junction or association evidence is required.",
            }
        ],
    }

    calls = []

    def reject_relationship(**kwargs):
        calls.append(kwargs)
        raise SpecificationValidationError(validation_result)

    monkeypatch.setattr(
        specification_api,
        "data_model_access_service",
        SimpleNamespace(can_edit=lambda **kwargs: True),
    )
    monkeypatch.setattr(
        specification_api,
        "specification_service",
        SimpleNamespace(update_relationship=reject_relationship),
    )

    request = UpdateRelationshipRequest(
        existing=DeleteRelationshipRequest(
            source="Customer",
            target="Order",
            type="ONE_TO_MANY",
        ),
        relationship=CreateRelationshipRequest(
            source_entity="Customer",
            target_entity="Order",
            type="MANY_TO_MANY",
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            specification_api.update_relationship(
                data_model_id="test-model",
                request=request,
                user=AuthUser(
                    user_id="test-user",
                    email="test@example.com",
                    display_name="Test User",
                ),
            )
        )

    assert exc_info.value.status_code == 422
    assert exc_info.value.detail == validation_result
    assert len(calls) == 1
