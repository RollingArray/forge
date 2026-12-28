"""Tests for capability diagnostic translation."""

from types import SimpleNamespace

from app.constants import diagnostic_vocabulary as diagnostic_codes
from app.services.specification.validation.orchestration.capability_diagnostics import (
    add_capability_diagnostics,
)


def translate(diagnostics):
    findings = []
    analysis = SimpleNamespace(
        diagnostics=diagnostics,
        relationships=[],
    )
    add_capability_diagnostics(
        analysis,
        set(),
        lambda *finding: findings.append(finding),
    )
    return findings


def test_structural_and_planner_owned_diagnostics_are_suppressed():
    suppressed_codes = (
        diagnostic_codes.DIAGNOSTIC_INVALID_ENTITIES,
        diagnostic_codes.DIAGNOSTIC_EMPTY_ENTITIES,
        diagnostic_codes.DIAGNOSTIC_INVALID_ENTITY,
        diagnostic_codes.DIAGNOSTIC_DUPLICATE_ENTITY,
        diagnostic_codes.DIAGNOSTIC_INVALID_FOREIGN_KEYS,
        diagnostic_codes.DIAGNOSTIC_INVALID_FOREIGN_KEY,
        diagnostic_codes.DIAGNOSTIC_INVALID_FOREIGN_KEY_ENDPOINT,
        diagnostic_codes.DIAGNOSTIC_INVALID_FOREIGN_KEY_MAPPING,
        diagnostic_codes.DIAGNOSTIC_SELF_REFERENCING_FOREIGN_KEY,
        diagnostic_codes.DIAGNOSTIC_DUPLICATE_FOREIGN_KEY_FIELD,
        diagnostic_codes.DIAGNOSTIC_FOREIGN_KEY_FIELD_MISSING,
        diagnostic_codes.DIAGNOSTIC_FOREIGN_KEY_PARENT_IDENTITY_MISSING,
        diagnostic_codes.DIAGNOSTIC_FOREIGN_KEY_TARGET_IDENTITY_MISMATCH,
        diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIPS,
        diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP,
        diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP_ENDPOINT,
        diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP_PARTICIPATION,
        diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_RELATIONSHIP_TYPE,
        diagnostic_codes.DIAGNOSTIC_UNKNOWN_RELATIONSHIP_ENTITY,
        diagnostic_codes.DIAGNOSTIC_UNKNOWN_RELATIONSHIP_FIELD,
        diagnostic_codes.DIAGNOSTIC_INVALID_IDENTITY_FIELDS,
        diagnostic_codes.DIAGNOSTIC_IDENTITY_FIELD_MISSING,
        diagnostic_codes.DIAGNOSTIC_INVALID_POPULATION_COUNT,
        diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_SCALING,
        diagnostic_codes.DIAGNOSTIC_FIXED_COUNT_MISSING,
    )

    diagnostics = [
        {
            "code": code,
            "severity": "ERROR",
            "message": f"Message for {code}",
            "subject": "CUSTOMER",
        }
        for code in suppressed_codes
    ]

    assert translate(diagnostics) == []


def test_unsupported_local_identity_remains_generation_finding():
    message = "Local identity capacity is unsupported."

    findings = translate([{
        "code": diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_LOCAL_IDENTITY,
        "severity": "ERROR",
        "message": message,
        "subject": "CUSTOMER.CODE",
    }])

    assert len(findings) == 1
    finding = findings[0]
    assert finding[0] == "unsupported"
    assert finding[1] == "Generation"
    assert finding[2] == "Unsupported Local Identity"
    assert finding[3] == message
    assert finding[4] == "CUSTOMER"
    assert finding[5] == "CODE"


def test_unsupported_many_to_many_remains_relationship_finding():
    message = "Explicit junction or association evidence is required."

    findings = translate([{
        "code": diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_MANY_TO_MANY,
        "severity": "ERROR",
        "message": message,
        "subject": "CUSTOMER.ORDER",
    }])

    assert len(findings) == 1
    finding = findings[0]
    assert finding[0] == "unsupported"
    assert finding[1] == "Relationship"
    assert finding[2] == "Unsupported Many To Many"
    assert finding[3] == message


def test_identity_capability_diagnostic_remains_entity_error():
    message = "Identity coverage is incomplete."

    findings = translate([{
        "code": diagnostic_codes.DIAGNOSTIC_IDENTITY_COVERAGE_INCOMPLETE,
        "severity": "ERROR",
        "message": message,
        "subject": "CUSTOMER",
    }])

    assert len(findings) == 1
    finding = findings[0]
    assert finding[0] == "error"
    assert finding[1] == "Entity"
    assert finding[2] == "Identity Coverage Incomplete"
    assert finding[3] == message
    assert finding[4] == "CUSTOMER"


def test_missing_code_uses_capability_validation_fallback():
    findings = translate([{
        "severity": "ERROR",
        "message": "Missing diagnostic code.",
        "subject": "",
    }])

    assert len(findings) == 1
    assert findings[0][2] == "Capability Validation"


def test_identity_structure_capability_diagnostics_are_not_suppressed():
    codes = (
        diagnostic_codes.DIAGNOSTIC_PARTIAL_COMPOSITE_IDENTITY_FK,
        diagnostic_codes.DIAGNOSTIC_OVERLAPPING_IDENTITY_COMPONENTS,
    )

    diagnostics = [
        {
            "code": code,
            "severity": "ERROR",
            "message": f"Message for {code}",
            "subject": "CUSTOMER",
        }
        for code in codes
    ]

    findings = translate(diagnostics)

    assert len(findings) == 2
    assert all(finding[0] == "error" for finding in findings)
    assert all(finding[1] == "Entity" for finding in findings)


def test_relationship_mapping_capability_diagnostics_are_not_suppressed():
    codes = (
        diagnostic_codes.DIAGNOSTIC_INVALID_RELATIONSHIP_MAPPING,
        diagnostic_codes.DIAGNOSTIC_RELATIONSHIP_FK_NOT_FOUND,
    )

    diagnostics = [
        {
            "code": code,
            "severity": "ERROR",
            "message": f"Message for {code}",
            "subject": "CUSTOMER.ORDER",
        }
        for code in codes
    ]

    findings = translate(diagnostics)

    assert len(findings) == 2
    assert all(finding[0] == "error" for finding in findings)
    assert all(finding[1] == "Relationship" for finding in findings)


def test_relationship_mapping_warning_remains_non_blocking_warning():
    findings = translate([{
        "code": diagnostic_codes.DIAGNOSTIC_RELATIONSHIP_FK_NOT_FOUND,
        "severity": "WARNING",
        "message": "Relationship FK mapping is unresolved.",
        "subject": "CUSTOMER.ORDER",
    }])

    assert len(findings) == 1
    finding = findings[0]
    assert finding[0] == "warning"
    assert finding[1] == "Relationship"
    assert finding[3] == "Relationship FK mapping is unresolved."
