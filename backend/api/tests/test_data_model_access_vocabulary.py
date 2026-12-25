"""test_data_model_access_vocabulary.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Verify the effective data model access role contract.

Responsibilities:
-----------------
- Accept owner and collaboration access roles.
- Preserve canonical collaboration role enum values.
- Reject unsupported effective access roles.
"""

import pytest
from pydantic import TypeAdapter, ValidationError

from app.constants.data_model_access import (
    DataModelAccessRole,
    DataModelEffectiveAccessRole,
)


ROLE_ADAPTER = TypeAdapter(DataModelEffectiveAccessRole)


@pytest.mark.parametrize(
    "role",
    [
        "OWNER",
        DataModelAccessRole.CONTRIBUTOR,
        DataModelAccessRole.VIEWER,
    ],
)
def test_effective_access_role_accepts_supported_roles(role):
    validated = ROLE_ADAPTER.validate_python(role)

    assert str(validated) == str(role)
    assert ROLE_ADAPTER.dump_python(validated, mode="json") == str(role)


def test_effective_access_role_preserves_collaboration_enum():
    assert DataModelAccessRole.CONTRIBUTOR.value == "CONTRIBUTOR"
    assert DataModelAccessRole.VIEWER.value == "VIEWER"


@pytest.mark.parametrize("role", ["ADMIN", "EDITOR", "UNKNOWN", ""])
def test_effective_access_role_rejects_unsupported_roles(role):
    with pytest.raises(ValidationError):
        ROLE_ADAPTER.validate_python(role)
