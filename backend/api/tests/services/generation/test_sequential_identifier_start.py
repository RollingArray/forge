import pytest
from pydantic import ValidationError

from app.models.field_identity_model_model import FieldIdentityModel
from app.services.generation.engine.entity_identity_values import local_identity_values
from app.services.generation.engine.generator import GenerationError, Generator
from app.services.shared.validation.field_generation import validate_field_generation


def test_identity_model_defaults_start_to_one():
    identity = FieldIdentityModel(strategy="SEQUENTIAL_ID")
    assert identity.start == 1


def test_identity_model_uuid_has_no_sequential_start():
    identity = FieldIdentityModel(strategy="UUID")
    assert identity.start is None
    assert identity.model_dump(exclude_none=True) == {"strategy": "UUID"}


def test_identity_model_uuid_rejects_sequential_start():
    with pytest.raises(ValidationError, match="start is only valid"):
        FieldIdentityModel(strategy="UUID", start=1)


def test_identity_model_accepts_custom_start():
    identity = FieldIdentityModel(strategy="SEQUENTIAL_ID", start=8001)
    assert identity.start == 8001


@pytest.mark.parametrize("start", [0, -1, True, 1.5, "8001"])
def test_identity_model_rejects_invalid_start(start):
    with pytest.raises(ValidationError):
        FieldIdentityModel(strategy="SEQUENTIAL_ID", start=start)


def test_direct_identifier_generation_applies_start():
    generator = Generator(seed=1)
    field = {
        "name": "Work Center/Resource",
        "type": "IDENTIFIER",
        "identity": {
            "strategy": "SEQUENTIAL_ID",
            "start": 8001,
        },
    }

    # Row numbers are global and one-based, including across chunks.
    first_chunk = [
        generator.generate_value(field, row_number)
        for row_number in (1, 2)
    ]
    second_chunk = [
        generator.generate_value(field, row_number)
        for row_number in (3, 4)
    ]

    assert first_chunk == [8001, 8002]
    assert second_chunk == [8003, 8004]


def test_local_identity_domain_applies_start():
    field = {
        "name": "Work Center/Resource",
        "type": "IDENTIFIER",
        "identity": {
            "strategy": "SEQUENTIAL_ID",
            "start": 8001,
        },
    }

    values = local_identity_values(
        field=field,
        target_rows=4,
        error_type=ValueError,
    )

    assert list(values) == [8001, 8002, 8003, 8004]


def test_local_identity_domain_defaults_to_one():
    field = {
        "name": "Work Center/Resource",
        "type": "IDENTIFIER",
        "identity": {"strategy": "SEQUENTIAL_ID"},
    }

    values = local_identity_values(
        field=field,
        target_rows=3,
        error_type=ValueError,
    )

    assert list(values) == [1, 2, 3]


@pytest.mark.parametrize("start", [0, -1, True, 1.5, "8001"])
def test_shared_validation_rejects_invalid_start(start):
    field = {
        "name": "Work Center/Resource",
        "type": "IDENTIFIER",
        "identity": {
            "strategy": "SEQUENTIAL_ID",
            "start": start,
        },
    }

    errors = validate_field_generation(field)
    assert any("identity.start" in error for error in errors)


def test_generator_rejects_invalid_start():
    field = {
        "name": "Work Center/Resource",
        "type": "IDENTIFIER",
        "identity": {
            "strategy": "SEQUENTIAL_ID",
            "start": True,
        },
    }

    with pytest.raises(GenerationError):
        Generator(seed=1).generate_value(field, 1)
