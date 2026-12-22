from contextlib import contextmanager
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.models.specification_field_model import (
    CreateFieldRequest,
    UpdateFieldRequest,
)
from app.services.specification.core.service import SpecificationService
from app.services.specification.validation.service import SpecificationValidationService
from app.services.specification.validation.errors import (
    SpecificationValidationError,
)
from app.models.specification_foreign_key_model import (
    CreateForeignKeyRequest,
    ExistingForeignKeyRequest,
    UpdateForeignKeyRequest,
)
from app.models.specification_relationship_model import CreateRelationshipRequest


DATA_MODEL_ID = "MODEL-TEST"
ACTOR_USER_ID = "USER-TEST"
ENTITY_NAME = "ORGANIZATION"


class FakeSpecificationRepository:
    def __init__(self, specification):
        self.specification = deepcopy(specification)
        self.saved = []

    @contextmanager
    def transaction(self, data_model_id):
        yield

    def get_or_create(self, **kwargs):
        return deepcopy(self.specification)

    def save(self, *, data_model_id, specification):
        saved_specification = deepcopy(specification)
        self.saved.append(saved_specification)
        self.specification = deepcopy(saved_specification)
        return deepcopy(saved_specification)


class FakeDataModelRepository:
    def get_by_id_any(self, *, data_model_id):
        return SimpleNamespace(
            name="Test Model",
            description="Specification service test",
            owner_user_id=ACTOR_USER_ID,
        )


class FakeValidationService:
    def validate(self, specification):
        field_names = {
            field.get("name")
            for entity in specification.get("entities", [])
            for field in entity.get("fields", [])
        }

        valid = "INVALID_FIELD" not in field_names

        return {
            "can_continue": valid,
            "errors": 0 if valid else 1,
            "warnings": 0,
            "findings": [],
        }


def build_service():
    specification = {
        "name": "Test Model",
        "version": "1.0",
        "entities": [
            {
                "name": ENTITY_NAME,
                "fields": [
                    {
                        "name": "ORGANIZATION_ID",
                        "type": "IDENTIFIER",
                    }
                ],
            }
        ],
    }

    repository = FakeSpecificationRepository(specification)
    activity_service = MagicMock()

    service = SpecificationService(
        data_model_repository=FakeDataModelRepository(),
        specification_repository=repository,
        activity_service=activity_service,
        specification_validation_service=FakeValidationService(),
    )

    return service, repository, specification


def test_create_field_rejects_invalid_candidate_without_persisting():
    service, repository, original = build_service()

    request = CreateFieldRequest.model_validate({
        "name": "INVALID_FIELD",
        "type": "STRING",
    })

    with pytest.raises(SpecificationValidationError):
        service.create_field(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            entity_name=ENTITY_NAME,
            request=request,
        )

    assert repository.saved == []
    assert repository.specification == original


def test_create_field_persists_valid_candidate():
    service, repository, _ = build_service()

    request = CreateFieldRequest.model_validate({
        "name": "DESCRIPTION",
        "type": "STRING",
    })

    result = service.create_field(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        entity_name=ENTITY_NAME,
        request=request,
    )

    assert result["name"] == "DESCRIPTION"
    assert len(repository.saved) == 1

    saved_fields = repository.saved[0]["entities"][0]["fields"]
    assert any(field["name"] == "DESCRIPTION" for field in saved_fields)


def test_create_first_identifier_field_establishes_entity_identity():
    service, repository, _ = build_service()
    repository.specification["entities"][0]["fields"] = []

    request = CreateFieldRequest.model_validate({
        "name": "PRODUCT_ID",
        "type": "IDENTIFIER",
        "identity": {"strategy": "SEQUENTIAL_ID"},
    })

    result = service.create_field(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        entity_name=ENTITY_NAME,
        request=request,
    )

    assert result["name"] == "PRODUCT_ID"
    assert len(repository.saved) == 1

    saved_entity = repository.saved[0]["entities"][0]
    assert saved_entity["identity"]["fields"] == ["PRODUCT_ID"]
    assert saved_entity["fields"][0]["identity"] == {
        "strategy": "SEQUENTIAL_ID",
        "start": 1,
    }


def test_create_identifier_field_preserves_existing_composite_identity():
    service, repository, _ = build_service()

    entity = repository.specification["entities"][0]
    entity["fields"].append({
        "name": "TENANT_ID",
        "type": "STRING",
    })
    entity["identity"] = {
        "fields": ["ORGANIZATION_ID", "TENANT_ID"],
    }

    request = CreateFieldRequest.model_validate({
        "name": "SECONDARY_ID",
        "type": "IDENTIFIER",
        "identity": {"strategy": "SEQUENTIAL_ID"},
    })

    service.create_field(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        entity_name=ENTITY_NAME,
        request=request,
    )

    saved_entity = repository.saved[0]["entities"][0]
    assert saved_entity["identity"]["fields"] == [
        "ORGANIZATION_ID",
        "TENANT_ID",
    ]
    assert any(
        field["name"] == "SECONDARY_ID"
        for field in saved_entity["fields"]
    )


def test_update_field_rejects_invalid_candidate_without_persisting():
    service, repository, original = build_service()

    request = UpdateFieldRequest.model_validate({
        "name": "INVALID_FIELD",
    })

    with pytest.raises(SpecificationValidationError):
        service.update_field(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            entity_name=ENTITY_NAME,
            field_name="ORGANIZATION_ID",
            request=request,
        )

    assert repository.saved == []
    assert repository.specification == original


def test_update_field_persists_valid_candidate():
    service, repository, _ = build_service()

    request = UpdateFieldRequest.model_validate({
        "name": "ORG_ID",
    })

    result = service.update_field(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        entity_name=ENTITY_NAME,
        field_name="ORGANIZATION_ID",
        request=request,
    )

    assert result["name"] == "ORG_ID"
    assert len(repository.saved) == 1

    saved_fields = repository.saved[0]["entities"][0]["fields"]
    assert any(field["name"] == "ORG_ID" for field in saved_fields)
    assert not any(
        field["name"] == "ORGANIZATION_ID"
        for field in saved_fields
    )

def test_save_specification_applies_population_defaults_and_reports_assumptions():
    service, repository, _ = build_service()

    specification = {
        "name": "Test Model",
        "version": "1.0",
        "entities": [
            {"name": "SUPPLIER", "fields": []},
            {
                "name": "PURCHASE_ORDER",
                "fields": [],
                "population": {"count": 250, "scaling": "FIXED"},
            },
        ],
    }
    original = deepcopy(specification)
    assumptions = []

    result = service.save_specification(
        data_model_id=DATA_MODEL_ID,
        specification=specification,
        default_assumptions=assumptions,
    )

    assert result is not None
    assert result["entities"][0]["population"] == {
        "count": 100,
        "scaling": "SCALABLE",
    }
    assert result["entities"][1]["population"] == {
        "count": 250,
        "scaling": "FIXED",
    }
    assert len(assumptions) == 2
    assert any(
        "SUPPLIER" in item and "count = 100" in item
        for item in assumptions
    )
    assert any(
        "SUPPLIER" in item and "SCALABLE" in item
        for item in assumptions
    )
    assert specification == original
    assert repository.saved[-1] == result


def test_save_specification_preserves_explicit_zero_population():
    service, repository, _ = build_service()

    specification = {
        "entities": [
            {
                "name": "SUPPLIER",
                "fields": [],
                "population": {"count": 0, "scaling": "FIXED"},
            }
        ]
    }
    assumptions = []

    result = service.save_specification(
        data_model_id=DATA_MODEL_ID,
        specification=specification,
        default_assumptions=assumptions,
    )

    assert result["entities"][0]["population"] == {
        "count": 0,
        "scaling": "FIXED",
    }
    assert assumptions == []
    assert len(repository.saved) == 1


def test_save_specification_remains_compatible_without_assumptions_output():
    service, repository, _ = build_service()

    result = service.save_specification(
        data_model_id=DATA_MODEL_ID,
        specification={
            "entities": [{"name": "SUPPLIER", "fields": []}]
        },
    )

    assert result["entities"][0]["population"]["count"] == 100
    assert len(repository.saved) == 1


def test_update_entity_identity_persists_valid_identity():
    service, repository, _ = build_service()

    result = service.update_entity_identity(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        entity_name=ENTITY_NAME,
        fields=["ORGANIZATION_ID"],
    )

    assert result["identity"]["fields"] == ["ORGANIZATION_ID"]
    assert len(repository.saved) == 1
    assert repository.saved[0]["entities"][0]["identity"] == {
        "fields": ["ORGANIZATION_ID"],
    }


def test_update_entity_identity_rejects_unknown_field_without_persisting():
    service, repository, original = build_service()

    with pytest.raises(ValueError, match="Unknown identity field"):
        service.update_entity_identity(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            entity_name=ENTITY_NAME,
            fields=["UNKNOWN_ID"],
        )

    assert repository.saved == []
    assert repository.specification == original


def test_update_entity_identity_does_not_rewrite_unchanged_identity():
    service, repository, _ = build_service()

    repository.specification["entities"][0]["identity"] = {
        "fields": ["ORGANIZATION_ID"],
    }

    result = service.update_entity_identity(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        entity_name=ENTITY_NAME,
        fields=["ORGANIZATION_ID"],
    )

    assert result["identity"]["fields"] == ["ORGANIZATION_ID"]
    assert repository.saved == []


def test_update_entity_identity_persists_composite_fields_in_order():
    service, repository, _ = build_service()

    repository.specification["entities"][0]["fields"].append({
        "name": "TENANT_ID",
        "type": "IDENTIFIER",
    })

    composite_fields = ["TENANT_ID", "ORGANIZATION_ID"]

    result = service.update_entity_identity(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        entity_name=ENTITY_NAME,
        fields=composite_fields,
    )

    assert result["identity"]["fields"] == composite_fields
    assert len(repository.saved) == 1
    assert repository.saved[0]["entities"][0]["identity"]["fields"] == composite_fields



def build_foreign_key_service(
    *,
    include_foreign_key=False,
    include_relationship=False,
    composite=False,
):
    """Build an isolated FK specification for service tests."""
    if composite:
        foreign_key = {
            "name": "FK_ORDER_TENANT_ID_ORGANIZATION_ID_CUSTOMER",
            "source": {
                "entity": "ORDER",
                "fields": ["TENANT_ID", "ORGANIZATION_ID"],
            },
            "target": {
                "entity": "CUSTOMER",
                "fields": ["TENANT_ID", "ORGANIZATION_ID"],
            },
        }
        entities = [
            {
                "name": "ORDER",
                "fields": [
                    {"name": "ORGANIZATION_ID", "type": "IDENTIFIER"},
                    {"name": "TENANT_ID", "type": "IDENTIFIER"},
                    {"name": "ALT_TENANT_ID", "type": "IDENTIFIER"},
                    {"name": "ALT_ORGANIZATION_ID", "type": "IDENTIFIER"},
                ],
            },
            {
                "name": "CUSTOMER",
                "fields": [
                    {"name": "TENANT_ID", "type": "IDENTIFIER"},
                    {"name": "ORGANIZATION_ID", "type": "IDENTIFIER"},
                ],
                "identity": {
                    "fields": ["TENANT_ID", "ORGANIZATION_ID"],
                },
            },
        ]
    else:
        foreign_key = {
            "name": "FK_ORDER_CUSTOMER_ID_CUSTOMER",
            "source": {
                "entity": "ORDER",
                "fields": ["CUSTOMER_ID"],
            },
            "target": {
                "entity": "CUSTOMER",
                "fields": ["CUSTOMER_ID"],
            },
        }
        entities = [
            {
                "name": "ORDER",
                "fields": [
                    {"name": "CUSTOMER_ID", "type": "IDENTIFIER"},
                    {"name": "ALT_CUSTOMER_ID", "type": "IDENTIFIER"},
                ],
            },
            {
                "name": "CUSTOMER",
                "fields": [
                    {"name": "CUSTOMER_ID", "type": "IDENTIFIER"},
                ],
                "identity": {"fields": ["CUSTOMER_ID"]},
            },
        ]

    specification = {
        "name": "Foreign Key Test Model",
        "version": "1.0",
        "entities": entities,
        "foreign_keys": (
            [deepcopy(foreign_key)] if include_foreign_key else []
        ),
        "relationships": [],
    }

    if include_relationship:
        fields = (
            ["TENANT_ID", "ORGANIZATION_ID"]
            if composite else ["CUSTOMER_ID"]
        )
        specification["relationships"].append({
            "source": {"entity": "CUSTOMER", "fields": list(fields)},
            "target": {"entity": "ORDER", "fields": list(fields)},
            "type": "ONE_TO_MANY",
            "source_participation": "MANDATORY",
            "target_participation": "OPTIONAL",
        })

    repository = FakeSpecificationRepository(specification)
    activity_service = MagicMock()
    service = SpecificationService(
        data_model_repository=FakeDataModelRepository(),
        specification_repository=repository,
        activity_service=activity_service,
        specification_validation_service=FakeValidationService(),
    )
    return service, repository, foreign_key


def make_foreign_key_request(
    *,
    source_entity="ORDER",
    source_fields=None,
    target_entity="CUSTOMER",
):
    return CreateForeignKeyRequest.model_validate({
        "source_entity": source_entity,
        "source_fields": source_fields or ["CUSTOMER_ID"],
        "target_entity": target_entity,
    })


def test_create_foreign_key_persists_single_field_mapping():
    service, repository, _ = build_foreign_key_service()

    result = service.create_foreign_key(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        request=make_foreign_key_request(),
    )

    assert result == {
        "name": "FK_ORDER_CUSTOMER_ID_CUSTOMER",
        "source": {
            "entity": "ORDER",
            "fields": ["CUSTOMER_ID"],
        },
        "target": {
            "entity": "CUSTOMER",
            "fields": ["CUSTOMER_ID"],
        },
    }
    assert len(repository.saved) == 1
    assert repository.saved[0]["foreign_keys"] == [result]


def test_create_foreign_key_persists_composite_identity_mapping():
    service, repository, _ = build_foreign_key_service(composite=True)

    result = service.create_foreign_key(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        request=make_foreign_key_request(
            source_fields=["TENANT_ID", "ORGANIZATION_ID"],
        ),
    )

    assert result["name"] == "FK_ORDER_TENANT_ID_ORGANIZATION_ID_CUSTOMER"
    assert result["source"]["fields"] == ["TENANT_ID", "ORGANIZATION_ID"]
    assert result["target"]["fields"] == ["TENANT_ID", "ORGANIZATION_ID"]
    assert len(repository.saved) == 1
    assert repository.saved[0]["foreign_keys"] == [result]


def test_create_foreign_key_preserves_target_identity_order():
    service, repository, _ = build_foreign_key_service(composite=True)

    result = service.create_foreign_key(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        request=make_foreign_key_request(
            source_fields=["ORGANIZATION_ID", "TENANT_ID"],
        ),
    )

    assert result["source"]["fields"] == ["ORGANIZATION_ID", "TENANT_ID"]
    assert result["target"]["fields"] == ["TENANT_ID", "ORGANIZATION_ID"]
    assert len(repository.saved) == 1


def test_create_foreign_key_rejects_missing_composite_source_field():
    service, repository, _ = build_foreign_key_service(composite=True)
    original = deepcopy(repository.specification)

    with pytest.raises(ValueError, match="Unknown source field"):
        service.create_foreign_key(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_foreign_key_request(
                source_fields=["TENANT_ID", "MISSING_FIELD"],
            ),
        )

    assert repository.saved == []
    assert repository.specification == original


@pytest.mark.parametrize(
    "source_fields",
    [
        ["TENANT_ID"],
        ["TENANT_ID", "ORGANIZATION_ID", "ALT_TENANT_ID"],
    ],
)
def test_create_foreign_key_rejects_composite_field_count_mismatch(
    source_fields,
):
    service, repository, _ = build_foreign_key_service(composite=True)
    original = deepcopy(repository.specification)

    with pytest.raises(
        ValueError,
        match="number of source fields must match",
    ):
        service.create_foreign_key(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_foreign_key_request(source_fields=source_fields),
        )

    assert repository.saved == []
    assert repository.specification == original


def test_create_foreign_key_rejects_duplicate_composite_mapping():
    service, repository, original_fk = build_foreign_key_service(
        composite=True,
        include_foreign_key=True,
    )

    with pytest.raises(ValueError, match="Foreign key already exists"):
        service.create_foreign_key(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_foreign_key_request(
                source_fields=["TENANT_ID", "ORGANIZATION_ID"],
            ),
        )

    assert repository.saved == []
    assert repository.specification["foreign_keys"] == [original_fk]


def test_create_foreign_key_rejects_self_reference_without_persisting():
    service, repository, _ = build_foreign_key_service()
    original = deepcopy(repository.specification)

    with pytest.raises(
        ValueError,
        match="must connect two different entities",
    ):
        service.create_foreign_key(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_foreign_key_request(
                source_entity="CUSTOMER",
                target_entity="CUSTOMER",
            ),
        )

    assert repository.saved == []
    assert repository.specification == original


def test_create_foreign_key_rejects_target_without_identity():
    service, repository, _ = build_foreign_key_service()
    repository.specification["entities"][1].pop("identity")
    original = deepcopy(repository.specification)

    with pytest.raises(ValueError, match="must define an identity"):
        service.create_foreign_key(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_foreign_key_request(),
        )

    assert repository.saved == []
    assert repository.specification == original


def test_create_foreign_key_rejects_missing_source_field():
    service, repository, _ = build_foreign_key_service()
    original = deepcopy(repository.specification)

    with pytest.raises(ValueError, match="Unknown source field"):
        service.create_foreign_key(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_foreign_key_request(
                source_fields=["MISSING_CUSTOMER_ID"],
            ),
        )

    assert repository.saved == []
    assert repository.specification == original


def test_create_foreign_key_rejects_duplicate_mapping():
    service, repository, original_fk = build_foreign_key_service(
        include_foreign_key=True,
    )

    with pytest.raises(ValueError, match="Foreign key already exists"):
        service.create_foreign_key(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_foreign_key_request(),
        )

    assert repository.saved == []
    assert repository.specification["foreign_keys"] == [original_fk]


def test_update_foreign_key_persists_valid_mapping():
    service, repository, original_fk = build_foreign_key_service(
        include_foreign_key=True,
    )

    result = service.update_foreign_key(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        request=UpdateForeignKeyRequest.model_validate({
            "existing": {"name": original_fk["name"]},
            "foreign_key": {
                "source_entity": "ORDER",
                "source_fields": ["ALT_CUSTOMER_ID"],
                "target_entity": "CUSTOMER",
            },
        }),
    )

    assert result["name"] == "FK_ORDER_ALT_CUSTOMER_ID_CUSTOMER"
    assert result["source"]["fields"] == ["ALT_CUSTOMER_ID"]
    assert result["target"]["fields"] == ["CUSTOMER_ID"]
    assert len(repository.saved) == 1
    assert repository.saved[0]["foreign_keys"] == [result]


def test_update_foreign_key_persists_composite_mapping():
    service, repository, original_fk = build_foreign_key_service(
        composite=True,
        include_foreign_key=True,
    )

    result = service.update_foreign_key(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        request=UpdateForeignKeyRequest.model_validate({
            "existing": {"name": original_fk["name"]},
            "foreign_key": {
                "source_entity": "ORDER",
                "source_fields": ["ALT_TENANT_ID", "ALT_ORGANIZATION_ID"],
                "target_entity": "CUSTOMER",
            },
        }),
    )

    assert result["name"] == (
        "FK_ORDER_ALT_TENANT_ID_ALT_ORGANIZATION_ID_CUSTOMER"
    )
    assert result["source"]["fields"] == [
        "ALT_TENANT_ID", "ALT_ORGANIZATION_ID"
    ]
    assert result["target"]["fields"] == ["TENANT_ID", "ORGANIZATION_ID"]
    assert len(repository.saved) == 1
    assert repository.saved[0]["foreign_keys"] == [result]


def test_update_foreign_key_rejects_incomplete_composite_mapping():
    service, repository, original_fk = build_foreign_key_service(
        composite=True,
        include_foreign_key=True,
    )

    with pytest.raises(
        ValueError,
        match="number of source fields must match",
    ):
        service.update_foreign_key(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=UpdateForeignKeyRequest.model_validate({
                "existing": {"name": original_fk["name"]},
                "foreign_key": {
                    "source_entity": "ORDER",
                    "source_fields": ["TENANT_ID"],
                    "target_entity": "CUSTOMER",
                },
            }),
        )

    assert repository.saved == []
    assert repository.specification["foreign_keys"] == [original_fk]


def test_update_foreign_key_rejects_invalid_source_field_without_persisting():
    service, repository, original_fk = build_foreign_key_service(
        include_foreign_key=True,
    )

    with pytest.raises(ValueError, match="Unknown source field"):
        service.update_foreign_key(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=UpdateForeignKeyRequest.model_validate({
                "existing": {"name": original_fk["name"]},
                "foreign_key": {
                    "source_entity": "ORDER",
                    "source_fields": ["UNKNOWN_FIELD"],
                    "target_entity": "CUSTOMER",
                },
            }),
        )

    assert repository.saved == []
    assert repository.specification["foreign_keys"] == [original_fk]


def test_delete_foreign_key_without_relationship_dependency():
    service, repository, original_fk = build_foreign_key_service(
        include_foreign_key=True,
    )

    service.delete_foreign_key(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        request=ExistingForeignKeyRequest(name=original_fk["name"]),
    )

    assert len(repository.saved) == 1
    assert repository.saved[0]["foreign_keys"] == []


def test_delete_foreign_key_is_blocked_by_dependent_relationship():
    service, repository, original_fk = build_foreign_key_service(
        include_foreign_key=True,
        include_relationship=True,
    )

    with pytest.raises(ValueError, match="because it is used by relationship"):
        service.delete_foreign_key(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=ExistingForeignKeyRequest(name=original_fk["name"]),
        )

    assert repository.saved == []
    assert repository.specification["foreign_keys"] == [original_fk]
    assert len(repository.specification["relationships"]) == 1

# ---------------------------------------------------------------------------
# Relationship service regression tests
# ---------------------------------------------------------------------------

def make_relationship_request(
    *,
    source_entity="CUSTOMER",
    target_entity="ORDER",
    relationship_type="ONE_TO_MANY",
    source_participation="MANDATORY",
    target_participation="OPTIONAL",
):
    return CreateRelationshipRequest.model_validate({
        "source_entity": source_entity,
        "target_entity": target_entity,
        "type": relationship_type,
        "source_participation": source_participation,
        "target_participation": target_participation,
    })


def test_create_relationship_persists_canonical_endpoints_and_activity():
    service, repository, foreign_key = build_foreign_key_service(
        include_foreign_key=True,
    )
    request = make_relationship_request()

    result = service.create_relationship(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        request=request,
    )

    assert result is not None
    assert result["source"]["entity"] == "CUSTOMER"
    assert result["target"]["entity"] == "ORDER"
    assert result["source"]["fields"] == ["CUSTOMER_ID"]
    assert result["target"]["fields"] == ["CUSTOMER_ID"]
    assert result["type"] == "ONE_TO_MANY"
    assert result["source_participation"] == "MANDATORY"
    assert result["target_participation"] == "OPTIONAL"

    assert len(repository.saved) == 1
    assert repository.saved[0]["relationships"] == [result]

    service._activity_service.record.assert_called_once()
    activity = service._activity_service.record.call_args.kwargs
    assert activity["activity_type"] == "RELATIONSHIP_ADDED"
    assert activity["actor_user_id"] == ACTOR_USER_ID
    assert activity["data_model_id"] == DATA_MODEL_ID
    assert activity["metadata"]["foreign_key"] == foreign_key["name"]


@pytest.mark.parametrize(
    ("request_kwargs", "error"),
    [
        (
            {"source_entity": "UNKNOWN"},
            "Unknown source entity",
        ),
        (
            {"target_entity": "UNKNOWN"},
            "Unknown target entity",
        ),
        (
            {"source_entity": "CUSTOMER", "target_entity": "CUSTOMER"},
            "different entities",
        ),
    ],
)
def test_create_relationship_rejects_invalid_endpoints_without_persisting(
    request_kwargs,
    error,
):
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
    )

    with pytest.raises(ValueError, match=error):
        service.create_relationship(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_relationship_request(**request_kwargs),
        )

    assert repository.saved == []
    service._activity_service.record.assert_not_called()



def test_create_relationship_rejects_incompatible_foreign_key_field_types():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
    )
    service._specification_validation_service = (
        SpecificationValidationService()
    )

    order_entity = next(
        entity
        for entity in repository.specification["entities"]
        if entity["name"] == "ORDER"
    )
    customer_id = next(
        field
        for field in order_entity["fields"]
        if field["name"] == "CUSTOMER_ID"
    )
    customer_id["type"] = "STRING"

    with pytest.raises(SpecificationValidationError) as exc_info:
        service.create_relationship(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_relationship_request(),
        )

    assert any(
        finding["title"] == "Incompatible foreign key field types"
        for finding in exc_info.value.findings
    )
    assert repository.saved == []
    service._activity_service.record.assert_not_called()


def test_update_relationship_rejects_incompatible_foreign_key_field_types():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
        include_relationship=True,
    )
    service._specification_validation_service = (
        SpecificationValidationService()
    )

    existing = deepcopy(repository.specification["relationships"][0])

    order_entity = next(
        entity
        for entity in repository.specification["entities"]
        if entity["name"] == "ORDER"
    )
    customer_id = next(
        field
        for field in order_entity["fields"]
        if field["name"] == "CUSTOMER_ID"
    )
    customer_id["type"] = "STRING"

    with pytest.raises(SpecificationValidationError) as exc_info:
        service.update_relationship(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            existing_relationship=existing,
            request=make_relationship_request(
                relationship_type="ONE_TO_ONE",
            ),
        )

    assert any(
        finding["title"] == "Incompatible foreign key field types"
        for finding in exc_info.value.findings
    )
    assert repository.saved == []
    service._activity_service.record.assert_not_called()


def test_create_relationship_rejects_missing_compatible_foreign_key():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=False,
    )

    with pytest.raises(ValueError, match="No compatible foreign key"):
        service.create_relationship(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_relationship_request(),
        )

    assert repository.saved == []
    service._activity_service.record.assert_not_called()


def test_create_relationship_rejects_multiple_compatible_foreign_keys():
    service, repository, foreign_key = build_foreign_key_service(
        include_foreign_key=True,
    )
    second_foreign_key = deepcopy(foreign_key)
    second_foreign_key["name"] = "FK_ORDER_ALT_CUSTOMER_ID_CUSTOMER"
    second_foreign_key["source"]["fields"] = ["ALT_CUSTOMER_ID"]
    repository.specification["foreign_keys"].append(second_foreign_key)

    with pytest.raises(ValueError, match="Multiple foreign keys exist"):
        service.create_relationship(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=make_relationship_request(),
        )

    assert repository.saved == []
    service._activity_service.record.assert_not_called()


def test_create_relationship_rejects_duplicate_without_persisting():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
    )
    request = make_relationship_request()

    service.create_relationship(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        request=request,
    )

    with pytest.raises(ValueError, match="Relationship already exists"):
        service.create_relationship(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            request=request,
        )

    assert len(repository.saved) == 1
    service._activity_service.record.assert_called_once()


def test_create_relationship_accepts_many_to_many_authoring_type():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
    )

    result = service.create_relationship(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        request=make_relationship_request(
            relationship_type="MANY_TO_MANY",
        ),
    )

    assert result["type"] == "MANY_TO_MANY"
    assert len(repository.saved) == 1
    assert repository.saved[0]["relationships"] == [result]


def test_update_relationship_persists_type_and_participation_changes():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
        include_relationship=True,
    )
    existing = deepcopy(repository.specification["relationships"][0])

    result = service.update_relationship(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        existing_relationship=existing,
        request=make_relationship_request(
            relationship_type="ONE_TO_ONE",
            source_participation="OPTIONAL",
            target_participation="MANDATORY",
        ),
    )

    assert result["source"] == existing["source"]
    assert result["target"] == existing["target"]
    assert result["type"] == "ONE_TO_ONE"
    assert result["source_participation"] == "OPTIONAL"
    assert result["target_participation"] == "MANDATORY"

    assert len(repository.saved) == 1
    assert repository.saved[0]["relationships"] == [result]

    service._activity_service.record.assert_called_once()
    activity = service._activity_service.record.call_args.kwargs
    assert activity["activity_type"] == "RELATIONSHIP_UPDATED"
    assert activity["metadata"]["previous"] == existing
    assert activity["metadata"]["updated"] == result


def test_update_relationship_rejects_relationship_that_does_not_exist():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
    )
    missing_relationship = {
        "source": {"entity": "CUSTOMER", "fields": ["CUSTOMER_ID"]},
        "target": {"entity": "ORDER", "fields": ["CUSTOMER_ID"]},
        "type": "ONE_TO_MANY",
        "source_participation": "MANDATORY",
        "target_participation": "OPTIONAL",
    }

    with pytest.raises(ValueError, match="Relationship not found"):
        service.update_relationship(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            existing_relationship=missing_relationship,
            request=make_relationship_request(
                relationship_type="ONE_TO_ONE",
            ),
        )

    assert repository.saved == []
    service._activity_service.record.assert_not_called()


def test_update_relationship_rejects_missing_compatible_foreign_key():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
        include_relationship=True,
    )
    existing = deepcopy(repository.specification["relationships"][0])
    repository.specification["foreign_keys"] = []

    with pytest.raises(ValueError, match="No compatible foreign key"):
        service.update_relationship(
            data_model_id=DATA_MODEL_ID,
            actor_user_id=ACTOR_USER_ID,
            existing_relationship=existing,
            request=make_relationship_request(
                relationship_type="ONE_TO_ONE",
            ),
        )

    assert repository.saved == []
    service._activity_service.record.assert_not_called()


def test_update_relationship_with_no_changes_does_not_persist_or_record_activity():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
        include_relationship=True,
    )
    existing = deepcopy(repository.specification["relationships"][0])

    result = service.update_relationship(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        existing_relationship=existing,
        request=make_relationship_request(
            relationship_type=existing["type"],
            source_participation=existing["source_participation"],
            target_participation=existing["target_participation"],
        ),
    )

    assert result == existing
    assert repository.saved == []
    service._activity_service.record.assert_not_called()


def test_delete_relationship_removes_existing_relationship_and_records_activity():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
        include_relationship=True,
    )
    existing = deepcopy(repository.specification["relationships"][0])

    result = service.delete_relationship(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        relationship=existing,
    )

    assert result is True
    assert len(repository.saved) == 1
    assert repository.saved[0]["relationships"] == []

    service._activity_service.record.assert_called_once()
    activity = service._activity_service.record.call_args.kwargs
    assert activity["activity_type"] == "RELATIONSHIP_DELETED"
    assert activity["metadata"] == existing



def test_delete_relationship_allows_dependent_foreign_key_deletion():
    service, repository, original_fk = build_foreign_key_service(
        include_foreign_key=True,
        include_relationship=True,
    )
    existing = deepcopy(repository.specification["relationships"][0])

    # First delete the dependent relationship.
    result = service.delete_relationship(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        relationship=existing,
    )

    assert result is True
    assert len(repository.saved) == 1
    assert repository.saved[-1]["relationships"] == []
    assert repository.saved[-1]["foreign_keys"] == [original_fk]

    # Then delete the formerly dependent foreign key.
    deleted_fk = service.delete_foreign_key(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        request=ExistingForeignKeyRequest(name=original_fk["name"]),
    )

    assert deleted_fk == original_fk
    assert len(repository.saved) == 2
    assert repository.saved[-1]["relationships"] == []
    assert repository.saved[-1]["foreign_keys"] == []

    assert service._activity_service.record.call_count == 2

    activity_types = [
        call.kwargs["activity_type"].name
        for call in service._activity_service.record.call_args_list
    ]
    assert activity_types == [
        "RELATIONSHIP_DELETED",
        "FOREIGN_KEY_DELETED",
    ]


def test_delete_relationship_returns_false_for_missing_relationship():
    service, repository, _ = build_foreign_key_service(
        include_foreign_key=True,
        include_relationship=True,
    )
    missing_relationship = {
        "source": {"entity": "CUSTOMER", "fields": ["CUSTOMER_ID"]},
        "target": {"entity": "ORDER", "fields": ["CUSTOMER_ID"]},
        "type": "ONE_TO_ONE",
        "source_participation": "MANDATORY",
        "target_participation": "OPTIONAL",
    }

    result = service.delete_relationship(
        data_model_id=DATA_MODEL_ID,
        actor_user_id=ACTOR_USER_ID,
        relationship=missing_relationship,
    )

    assert result is False
    assert repository.saved == []
    assert len(repository.specification["relationships"]) == 1
    service._activity_service.record.assert_not_called()
