"""
File: test_validator.py
Generation Validator Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies dataset validation rules and evidence produced by the generation validator.

Responsibilities:
-----------------
- Test identity, semantic uniqueness, typed values, and domain constraints.
- Verify foreign-key and relationship participation rules.
- Check malformed artifact handling and validation-stage reporting.
"""
from __future__ import annotations

import csv
import hashlib
from contextlib import contextmanager
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.models.specification_relationship_model import CreateRelationshipRequest
from app.services.specification.core.service import SpecificationService

from app.constants.generation import GENERATION_ALGORITHM_VERSION
from pathlib import Path

from app.services.generation.artifacts.reader import (
    GenerationArtifactReader,
)
from app.services.generation.persistence.checkpoint_store import (
    GenerationCheckpointStore,
)
from app.models.generation_persistence import GenerationArtifactEvidence
from app.services.generation.validation.validator import (
    GenerationValidator,
)


def _write_chunk(
    *,
    root: Path,
    job_id: str,
    entity_name: str,
    chunk_number: int,
    rows: list[dict[str, str | None]],
) -> None:
    directory = (
        root
        / "data_model"
        / "TEST-MODEL"
        / "generation"
        / job_id
        / "generated"
        / entity_name
        / "chunks"
    )
    directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    path = directory / f"chunk_{chunk_number:06d}.csv"

    with path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys()),
        )
        writer.writeheader()
        writer.writerows(rows)


def _validator(tmp_path: Path) -> GenerationValidator:
    reader = GenerationArtifactReader()
    reader._data_directory = tmp_path

    checkpoint_store = GenerationCheckpointStore()
    checkpoint_store._root = tmp_path / "data_model"

    reader._checkpoint_store = checkpoint_store

    return GenerationValidator(
        artifact_reader=reader,
    )


def _commit_chunks(
    *,
    root: Path,
    job_id: str,
    specification: dict,
) -> None:
    """Create a v2 manifest and commit evidence for the written CSV chunks."""

    data_model_id = "TEST-MODEL"
    job_directory = (
        root / "data_model" / data_model_id / "generation" / job_id
    )
    generated_root = job_directory / "generated"

    entity_targets = {
        entity["name"]: entity.get("population", {}).get("count", 0)
        for entity in specification.get("entities", [])
    }

    chunk_files_by_entity = {}
    multi_chunk_sizes = []

    for entity_name in entity_targets:
        chunk_directory = generated_root / entity_name / "chunks"
        chunk_files = sorted(
            (
                path
                for path in chunk_directory.glob("chunk_*.csv")
                if path.stem.removeprefix("chunk_").isdigit()
            ),
            key=lambda path: int(
                path.stem.removeprefix("chunk_")
            ),
        )
        chunk_files_by_entity[entity_name] = chunk_files

        if len(chunk_files) > 1:
            with chunk_files[0].open(
                "r", newline="", encoding="utf-8"
            ) as handle:
                first_chunk_rows = sum(1 for _ in csv.DictReader(handle))
            multi_chunk_sizes.append(first_chunk_rows)

    if multi_chunk_sizes:
        if len(set(multi_chunk_sizes)) != 1:
            raise AssertionError(
                "Multi-chunk validator fixtures must use a consistent "
                f"chunk size; found {multi_chunk_sizes}."
            )
        chunk_size = multi_chunk_sizes[0]
    else:
        chunk_size = max(entity_targets.values(), default=1)
        chunk_size = max(chunk_size, 1)

    checkpoint_store = GenerationCheckpointStore()
    checkpoint_store._root = root / "data_model"

    attempt_id = "validator-test-attempt"
    seed = (specification.get("generation") or {}).get("seed", 1)

    checkpoint_store.initialize(
        data_model_id=data_model_id,
        job_id=job_id,
        specification=specification,
        seed=seed,
        chunk_size=chunk_size,
        algorithm_version=GENERATION_ALGORITHM_VERSION,
        attempt_id=attempt_id,
        entity_targets=entity_targets,
    )

    for entity_name, chunk_files in chunk_files_by_entity.items():
        target_rows = entity_targets[entity_name]

        for chunk_path in chunk_files:
            chunk_number = int(
                chunk_path.stem.removeprefix("chunk_")
            )
            row_start = (chunk_number - 1) * chunk_size

            with chunk_path.open(
                "r", newline="", encoding="utf-8"
            ) as handle:
                row_count = sum(1 for _ in csv.DictReader(handle))

            expected_row_count = min(
                chunk_size,
                target_rows - row_start,
            )
            if row_count != expected_row_count:
                raise AssertionError(
                    f"{entity_name} chunk {chunk_number}: expected "
                    f"{expected_row_count} rows for v2 chunk size "
                    f"{chunk_size}, found {row_count}."
                )

            content = chunk_path.read_bytes()
            artifact = GenerationArtifactEvidence(
                path=chunk_path.relative_to(job_directory).as_posix(),
                size_bytes=len(content),
                sha256=hashlib.sha256(content).hexdigest(),
            )

            checkpoint_store.commit_chunk(
                data_model_id=data_model_id,
                job_id=job_id,
                attempt_id=attempt_id,
                entity_name=entity_name,
                chunk_number=chunk_number,
                row_start=row_start,
                row_count=row_count,
                artifact=artifact,
            )



def _semantic_unique_specification(
    *,
    field_name: str = "DESCRIPTION",
) -> dict:
    return {
        "entities": [
            {
                "name": "PRODUCT",
                "population": {"count": 3},
                "fields": [
                    {"name": "ID", "type": "INTEGER"},
                    {
                        "name": field_name,
                        "type": "STRING",
                        "generation": {
                            "strategy": "RANDOM",
                            "generator": "SEMANTIC",
                            "parameters": {
                                "description": "Unique product description",
                                "mode": "UNIQUE",
                            },
                        },
                    },
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
    }


def _semantic_rule(result, field_name: str = "DESCRIPTION") -> dict:
    rule_id = f"semantic_unique:PRODUCT.{field_name}"
    return next(
        rule
        for rule in result.evidence.rule_results
        if rule["rule_id"] == rule_id
    )


def test_semantic_unique_validation_detects_duplicates_across_chunks(
    tmp_path: Path,
) -> None:
    job_id = "SEM-UNIQUE-CROSS-CHUNK"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "DESCRIPTION": "Alpha"},
            {"ID": "2", "DESCRIPTION": "Beta"},
        ],
    )
    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=2,
        rows=[
            {"ID": "3", "DESCRIPTION": "Alpha"},
        ],
    )

    specification = _semantic_unique_specification()
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = _semantic_rule(result)
    assert not result.valid
    assert rule["status"] == "FAILED"
    assert rule["details"]["rows_checked"] == 3
    assert rule["details"]["duplicate_count"] == 1
    assert any("semantic UNIQUE field" in error for error in result.errors)


def test_semantic_unique_validation_normalizes_case_and_whitespace(
    tmp_path: Path,
) -> None:
    job_id = "SEM-UNIQUE-NORMALIZATION"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "DESCRIPTION": "Alpha"},
            {"ID": "2", "DESCRIPTION": "  aLPHa  "},
            {"ID": "3", "DESCRIPTION": "Beta"},
        ],
    )

    specification = _semantic_unique_specification()
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = _semantic_rule(result)
    assert not result.valid
    assert rule["status"] == "FAILED"
    assert rule["details"]["duplicate_count"] == 1


def test_semantic_unique_duplicate_fails_even_when_values_are_missing(
    tmp_path: Path,
) -> None:
    job_id = "SEM-UNIQUE-DUPLICATE-AND-MISSING"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "DESCRIPTION": "Alpha"},
            {"ID": "2", "DESCRIPTION": ""},
            {"ID": "3", "DESCRIPTION": " alpha "},
        ],
    )

    specification = _semantic_unique_specification()
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = _semantic_rule(result)
    assert rule["status"] == "FAILED"
    assert rule["details"]["duplicate_count"] == 1
    assert rule["details"]["missing_value_count"] == 1
    assert not result.valid


def test_semantic_unique_validation_passes_for_unique_values(
    tmp_path: Path,
) -> None:
    job_id = "SEM-UNIQUE-PASS"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "DESCRIPTION": "Alpha"},
            {"ID": "2", "DESCRIPTION": "Beta"},
            {"ID": "3", "DESCRIPTION": "Gamma"},
        ],
    )

    specification = _semantic_unique_specification()
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = _semantic_rule(result)
    assert rule["status"] == "PASSED"
    assert rule["details"]["rows_checked"] == 3
    assert rule["details"]["unique_values"] == 3


def test_semantic_unique_validation_does_not_pass_missing_values(
    tmp_path: Path,
) -> None:
    job_id = "SEM-UNIQUE-MISSING"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "DESCRIPTION": "Alpha"},
            {"ID": "2", "DESCRIPTION": ""},
            {"ID": "3", "DESCRIPTION": "Gamma"},
        ],
    )

    specification = _semantic_unique_specification()
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = _semantic_rule(result)
    assert rule["status"] == "NOT_EVALUATED"
    assert rule["details"]["missing_value_count"] == 1


def test_semantic_unique_validation_does_not_pass_unreadable_artifacts(
    tmp_path: Path,
    monkeypatch,
) -> None:
    job_id = "SEM-UNIQUE-UNREADABLE"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "DESCRIPTION": "Alpha"},
            {"ID": "2", "DESCRIPTION": "Beta"},
            {"ID": "3", "DESCRIPTION": "Gamma"},
        ],
    )

    specification = _semantic_unique_specification()
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    validator = _validator(tmp_path)
    original_iter = validator._iter_typed_rows

    def fail_on_semantic_scan(**kwargs):
        import inspect

        frame = inspect.currentframe()
        caller = frame.f_back if frame is not None else None

        while (
            caller is not None
            and caller.f_code.co_name != "validate_semantic_uniqueness"
        ):
            caller = caller.f_back

        if (
            caller is not None
            and kwargs.get("entity_name") == "PRODUCT"
        ):
            raise OSError("simulated committed artifact read failure")

        yield from original_iter(**kwargs)

    monkeypatch.setattr(validator, "_iter_typed_rows", fail_on_semantic_scan)

    result = validator.validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = _semantic_rule(result)
    assert rule["status"] == "NOT_EVALUATED"
    assert "simulated committed artifact read failure" in (
        rule["details"]["evaluation_error"]
    )
    assert not result.valid
    assert any(
        "could not evaluate semantic unique" in error.lower()
        for error in result.errors
    )


def test_validation_counts_committed_rows(
    tmp_path: Path,
) -> None:
    job_id = "JOB-1"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="CUSTOMER",
        chunk_number=1,
        rows=[
            {"ID": "1"},
            {"ID": "2"},
        ],
    )

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="CUSTOMER",
        chunk_number=2,
        rows=[
            {"ID": "3"},
        ],
    )

    specification = {
        "entities": [
            {
                "name": "CUSTOMER",
                "population": {"count": 3},
                "fields": [
                    {
                        "name": "ID",
                        "type": "INTEGER",
                    },
                ],
                "identity": {
                    "fields": ["ID"],
                },
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert result.valid
    assert result.expected_rows == 3
    assert result.generated_rows == 3
    assert result.errors == []


def test_validation_detects_duplicate_identity(
    tmp_path: Path,
) -> None:
    job_id = "JOB-2"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="CUSTOMER",
        chunk_number=1,
        rows=[
            {"ID": "1"},
            {"ID": "1"},
        ],
    )

    specification = {
        "entities": [
            {
                "name": "CUSTOMER",
                "population": {"count": 2},
                "fields": [
                    {
                        "name": "ID",
                        "type": "INTEGER",
                    },
                ],
                "identity": {
                    "fields": ["ID"],
                },
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert not result.valid
    assert any(
        "duplicate identity" in error
        for error in result.errors
    )


def test_validation_detects_missing_identity_field(
    tmp_path: Path,
) -> None:
    job_id = "MISSING-IDENTITY-FIELD"

    # The CSV deliberately omits ID, although the specification
    # declares ID as the entity identity field.
    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="CUSTOMER",
        chunk_number=1,
        rows=[
            {"NAME": "Alice"},
        ],
    )

    specification = {
        "entities": [
            {
                "name": "CUSTOMER",
                "population": {"count": 1},
                "fields": [
                    {"name": "ID", "type": "STRING"},
                    {"name": "NAME", "type": "STRING"},
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert not result.valid
    assert any(
        "identity field 'ID' missing at row 1" in error
        for error in result.errors
    )

    identity_metric = result.evidence.primary_keys["entities"]["CUSTOMER"]
    assert identity_metric["missing_field_count"] == 1
    assert identity_metric["null_component_count"] == 0

    identity_rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["rule_id"] == "identity:CUSTOMER"
    )
    assert identity_rule["status"] == "FAILED"


def test_validation_converts_numeric_csv_values_for_constraints(
    tmp_path: Path,
) -> None:
    job_id = "JOB-3"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "PRICE": "25.50"},
            {"ID": "2", "PRICE": "30.00"},
        ],
    )

    specification = {
        "entities": [
            {
                "name": "PRODUCT",
                "population": {"count": 2},
                "fields": [
                    {
                        "name": "ID",
                        "type": "INTEGER",
                    },
                    {
                        "name": "PRICE",
                        "type": "DECIMAL",
                    },
                ],
                "identity": {
                    "fields": ["ID"],
                },
            },
        ],
        "constraints": [
            {
                "entity": "PRODUCT",
                "field": "PRICE",
                "operator": ">",
                "value": "0",
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert result.valid
    assert result.errors == []


def test_validation_detects_constraint_violation(
    tmp_path: Path,
) -> None:
    job_id = "JOB-4"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "PRICE": "-5.00"},
        ],
    )

    specification = {
        "entities": [
            {
                "name": "PRODUCT",
                "population": {"count": 1},
                "fields": [
                    {
                        "name": "ID",
                        "type": "INTEGER",
                    },
                    {
                        "name": "PRICE",
                        "type": "DECIMAL",
                    },
                ],
                "identity": {
                    "fields": ["ID"],
                },
            },
        ],
        "constraints": [
            {
                "entity": "PRODUCT",
                "field": "PRICE",
                "operator": ">",
                "value": "0",
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert not result.valid
    assert any(
        "constraint violated" in error
        for error in result.errors
    )


def test_validation_accepts_valid_foreign_key(
    tmp_path: Path,
) -> None:
    job_id = "JOB-5"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="CUSTOMER",
        chunk_number=1,
        rows=[
            {"ID": "1"},
            {"ID": "2"},
        ],
    )

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="ORDER",
        chunk_number=1,
        rows=[
            {"ID": "101", "CUSTOMER_ID": "1"},
            {"ID": "102", "CUSTOMER_ID": "2"},
        ],
    )

    specification = {
        "entities": [
            {
                "name": "CUSTOMER",
                "population": {"count": 2},
                "fields": [
                    {
                        "name": "ID",
                        "type": "INTEGER",
                    },
                ],
                "identity": {
                    "fields": ["ID"],
                },
            },
            {
                "name": "ORDER",
                "population": {"count": 2},
                "fields": [
                    {
                        "name": "ID",
                        "type": "INTEGER",
                    },
                    {
                        "name": "CUSTOMER_ID",
                        "type": "INTEGER",
                    },
                ],
                "identity": {
                    "fields": ["ID"],
                },
            },
        ],
        "foreign_keys": [
            {
                "name": "FK_ORDER_CUSTOMER",
                "source": {
                    "entity": "ORDER",
                    "fields": ["CUSTOMER_ID"],
                },
                "target": {
                    "entity": "CUSTOMER",
                    "fields": ["ID"],
                },
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert result.valid
    assert result.errors == []


def test_validation_detects_orphan_foreign_key(
    tmp_path: Path,
) -> None:
    job_id = "JOB-6"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="CUSTOMER",
        chunk_number=1,
        rows=[
            {"ID": "1"},
        ],
    )

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="ORDER",
        chunk_number=1,
        rows=[
            {"ID": "101", "CUSTOMER_ID": "99"},
        ],
    )

    specification = {
        "entities": [
            {
                "name": "CUSTOMER",
                "population": {"count": 1},
                "fields": [
                    {
                        "name": "ID",
                        "type": "INTEGER",
                    },
                ],
                "identity": {
                    "fields": ["ID"],
                },
            },
            {
                "name": "ORDER",
                "population": {"count": 1},
                "fields": [
                    {
                        "name": "ID",
                        "type": "INTEGER",
                    },
                    {
                        "name": "CUSTOMER_ID",
                        "type": "INTEGER",
                    },
                ],
                "identity": {
                    "fields": ["ID"],
                },
            },
        ],
        "foreign_keys": [
            {
                "name": "FK_ORDER_CUSTOMER",
                "source": {
                    "entity": "ORDER",
                    "fields": ["CUSTOMER_ID"],
                },
                "target": {
                    "entity": "CUSTOMER",
                    "fields": ["ID"],
                },
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert not result.valid
    assert any(
        "references missing CUSTOMER key" in error
        for error in result.errors
    )


@pytest.mark.parametrize(
    ("actual", "operator", "expected"),
    [
        (
            "0.100000000000000001",
            "<",
            "0.100000000000000002",
        ),
        (
            "0.100000000000000002",
            ">",
            "0.100000000000000001",
        ),
    ],
)
def test_validation_compares_decimal_constraints_exactly(
    tmp_path: Path,
    actual: str,
    operator: str,
    expected: str,
) -> None:
    job_id = "DECIMAL-EXACT"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "PRICE": actual},
        ],
    )

    specification = {
        "entities": [
            {
                "name": "PRODUCT",
                "population": {"count": 1},
                "fields": [
                    {"name": "ID", "type": "INTEGER"},
                    {"name": "PRICE", "type": "DECIMAL"},
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
        "constraints": [
            {
                "entity": "PRODUCT",
                "field": "PRICE",
                "operator": operator,
                "value": expected,
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert result.valid
    assert result.errors == []


@pytest.mark.parametrize(
    "identity_value",
    ["", "   ", None],
    ids=["empty-identity", "whitespace-identity", "null-identity"],
)
def test_validation_rejects_blank_identity_components(
    tmp_path: Path,
    identity_value: str,
) -> None:
    job_id = "BLANK-IDENTITY"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="CUSTOMER",
        chunk_number=1,
        rows=[
            {"ID": identity_value},
        ],
    )

    specification = {
        "entities": [
            {
                "name": "CUSTOMER",
                "population": {"count": 1},
                "fields": [
                    {"name": "ID", "type": "STRING"},
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert not result.valid
    assert any(
        "identity contains a null or blank component" in error
        for error in result.errors
    )

    identity_metric = result.evidence.primary_keys["entities"]["CUSTOMER"]
    assert identity_metric["null_component_count"] == 1

    identity_rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["rule_id"] == "identity:CUSTOMER"
    )
    assert identity_rule["status"] == "FAILED"

def _run_foreign_key_nullability_case(
    *,
    tmp_path: Path,
    parent_fields: list[str],
    child_reference_fields: list[str],
    parent_rows: list[dict[str, str | None]],
    child_rows: list[dict[str, str | None]],
    child_participation: str,
    relationship_type: str = "MANY_TO_ONE",
    source_participation: str | None = None,
    target_participation: str = "OPTIONAL",
    reverse_relationship: bool = False,
):
    job_id = "JOB-FK-NULLABILITY"

    specification = {
        "entities": [
            {
                "name": "PARENT",
                "population": {"count": len(parent_rows)},
                "fields": [
                    {"name": field, "type": "INTEGER"}
                    for field in parent_fields
                ],
                "identity": {"fields": parent_fields},
            },
            {
                "name": "CHILD",
                "population": {"count": len(child_rows)},
                "fields": [
                    {"name": field, "type": "INTEGER"}
                    for field in ["ID", *child_reference_fields]
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
        "foreign_keys": [
            {
                "name": "FK_CHILD_PARENT",
                "source": {
                    "entity": "CHILD",
                    "fields": child_reference_fields,
                },
                "target": {
                    "entity": "PARENT",
                    "fields": parent_fields,
                },
            },
        ],
        "relationships": [
            {
                "source": (
                    {
                        "entity": "PARENT",
                        "fields": parent_fields,
                    }
                    if reverse_relationship
                    else {
                        "entity": "CHILD",
                        "fields": child_reference_fields,
                    }
                ),
                "target": (
                    {
                        "entity": "CHILD",
                        "fields": child_reference_fields,
                    }
                    if reverse_relationship
                    else {
                        "entity": "PARENT",
                        "fields": parent_fields,
                    }
                ),
                "type": relationship_type,
                "source_participation": (
                    source_participation
                    if source_participation is not None
                    else (
                        "OPTIONAL"
                        if reverse_relationship
                        else child_participation
                    )
                ),
                "target_participation": (
                    target_participation
                    if not reverse_relationship
                    else child_participation
                ),
            },
        ],
    }

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PARENT",
        chunk_number=1,
        rows=parent_rows,
    )
    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="CHILD",
        chunk_number=1,
        rows=child_rows,
    )
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    return _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )



def test_service_updated_relationship_participation_is_enforced_by_validator(
    tmp_path: Path,
) -> None:
    class Repository:
        def __init__(self, specification):
            self.specification = deepcopy(specification)
            self.saved = []

        @contextmanager
        def transaction(self, data_model_id):
            yield

        def get_or_create(self, **kwargs):
            return deepcopy(self.specification)

        def save(self, *, data_model_id, specification):
            self.specification = deepcopy(specification)
            self.saved.append(deepcopy(specification))

    specification = {
        "name": "Relationship Participation Integration",
        "version": "1.0",
        "entities": [
            {
                "name": "CUSTOMER",
                "population": {"count": 2},
                "fields": [{"name": "CUSTOMER_ID", "type": "INTEGER"}],
                "identity": {"fields": ["CUSTOMER_ID"]},
            },
            {
                "name": "ORDER",
                "population": {"count": 1},
                "fields": [
                    {"name": "ORDER_ID", "type": "INTEGER"},
                    {"name": "CUSTOMER_ID", "type": "INTEGER"},
                ],
                "identity": {"fields": ["ORDER_ID"]},
            },
        ],
        "foreign_keys": [
            {
                "name": "FK_ORDER_CUSTOMER",
                "source": {
                    "entity": "ORDER",
                    "fields": ["CUSTOMER_ID"],
                },
                "target": {
                    "entity": "CUSTOMER",
                    "fields": ["CUSTOMER_ID"],
                },
            },
        ],
        "relationships": [
            {
                "source": {
                    "entity": "CUSTOMER",
                    "fields": ["CUSTOMER_ID"],
                },
                "target": {
                    "entity": "ORDER",
                    "fields": ["CUSTOMER_ID"],
                },
                "type": "ONE_TO_MANY",
                "source_participation": "MANDATORY",
                "target_participation": "OPTIONAL",
            },
        ],
    }

    repository = Repository(specification)
    validation_service = MagicMock()
    validation_service.validate.return_value = {
        "can_continue": True,
    }

    service = SpecificationService(
        data_model_repository=MagicMock(),
        specification_repository=repository,
        activity_service=MagicMock(),
        specification_validation_service=validation_service,
    )

    existing_relationship = deepcopy(specification["relationships"][0])

    updated_relationship = service.update_relationship(
        data_model_id="TEST-MODEL",
        actor_user_id="TEST-USER",
        existing_relationship=existing_relationship,
        request=CreateRelationshipRequest.model_validate({
            "source_entity": "CUSTOMER",
            "target_entity": "ORDER",
            "type": "ONE_TO_MANY",
            "source_participation": "MANDATORY",
            "target_participation": "MANDATORY",
        }),
    )

    assert updated_relationship is not None
    assert updated_relationship["target_participation"] == "MANDATORY"
    assert len(repository.saved) == 1

    saved_specification = repository.saved[0]
    assert saved_specification["relationships"] == [updated_relationship]

    job_id = "JOB-UPDATED-RELATIONSHIP-PARTICIPATION"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="CUSTOMER",
        chunk_number=1,
        rows=[
            {"CUSTOMER_ID": "1"},
            {"CUSTOMER_ID": "2"},
        ],
    )
    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="ORDER",
        chunk_number=1,
        rows=[
            {"ORDER_ID": "101", "CUSTOMER_ID": "1"},
        ],
    )

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=saved_specification,
    )

    result = _validator(tmp_path).validate(
        specification=saved_specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    relationship_rule = _relationship_rule(result)

    assert not result.valid
    assert relationship_rule["status"] == "FAILED"
    assert relationship_rule["evaluated"] is True
    assert relationship_rule["details"]["target_participation"] == "MANDATORY"
    assert relationship_rule["details"]["parents_without_children"] == 1
    assert any(
        "Mandatory parent-side participation" in error
        for error in result.errors
    )

def test_validation_accepts_null_optional_single_column_foreign_key(
    tmp_path: Path,
) -> None:
    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_ID"],
        child_reference_fields=["PARENT_REF"],
        parent_rows=[{"PARENT_ID": "1"}],
        child_rows=[{"ID": "101", "PARENT_REF": None}],
        child_participation="OPTIONAL",
    )

    assert result.valid
    assert result.errors == []

    relationship_rule = _relationship_rule(result)
    assert relationship_rule["status"] == "PASSED"
    assert relationship_rule["details"]["child_null_count"] == 1


@pytest.mark.parametrize(
    "reverse_relationship",
    [False, True],
    ids=["forward-fk-direction", "reverse-fk-direction"],
)
def test_validation_rejects_null_mandatory_single_column_foreign_key(
    tmp_path: Path,
    reverse_relationship: bool,
) -> None:
    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_ID"],
        child_reference_fields=["PARENT_REF"],
        parent_rows=[{"PARENT_ID": "1"}],
        child_rows=[{"ID": "101", "PARENT_REF": None}],
        child_participation="MANDATORY",
        source_participation=(
            "OPTIONAL" if reverse_relationship else "MANDATORY"
        ),
        target_participation="MANDATORY" if reverse_relationship else "OPTIONAL",
        reverse_relationship=reverse_relationship,
        relationship_type=(
            "ONE_TO_MANY" if reverse_relationship else "MANY_TO_ONE"
        ),
    )

    assert not result.valid
    assert any(
        "null or blank reference despite MANDATORY child participation"
        in error
        for error in result.errors
    )

    relationship_rule = _relationship_rule(result)
    assert relationship_rule["status"] == "FAILED"
    assert relationship_rule["details"]["child_null_count"] == 1
    assert any(
        "Mandatory child-side participation" in reason
        for reason in relationship_rule["details"]["reasons"]
    )


def test_validation_accepts_fully_null_optional_composite_foreign_key(
    tmp_path: Path,
) -> None:
    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_KEY_A", "PARENT_KEY_B"],
        child_reference_fields=["PARENT_REF_A", "PARENT_REF_B"],
        parent_rows=[{"PARENT_KEY_A": "1", "PARENT_KEY_B": "10"}],
        child_rows=[{
            "ID": "101",
            "PARENT_REF_A": None,
            "PARENT_REF_B": None,
        }],
        child_participation="OPTIONAL",
    )

    assert result.valid
    assert result.errors == []


def test_validation_rejects_partially_null_optional_composite_foreign_key(
    tmp_path: Path,
) -> None:
    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_KEY_A", "PARENT_KEY_B"],
        child_reference_fields=["PARENT_REF_A", "PARENT_REF_B"],
        parent_rows=[{"PARENT_KEY_A": "1", "PARENT_KEY_B": "10"}],
        child_rows=[{
            "ID": "101",
            "PARENT_REF_A": "1",
            "PARENT_REF_B": None,
        }],
        child_participation="OPTIONAL",
    )

    assert not result.valid
    assert any(
        "partially null composite key" in error
        for error in result.errors
    )


def test_validation_accepts_valid_composite_foreign_key(
    tmp_path: Path,
) -> None:
    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_KEY_A", "PARENT_KEY_B"],
        child_reference_fields=["PARENT_REF_A", "PARENT_REF_B"],
        parent_rows=[
            {"PARENT_KEY_A": "1", "PARENT_KEY_B": "10"},
            {"PARENT_KEY_A": "2", "PARENT_KEY_B": "20"},
        ],
        child_rows=[
            {
                "ID": "101",
                "PARENT_REF_A": "1",
                "PARENT_REF_B": "10",
            },
            {
                "ID": "102",
                "PARENT_REF_A": "2",
                "PARENT_REF_B": "20",
            },
        ],
        child_participation="MANDATORY",
    )

    assert result.valid
    assert result.errors == []

    foreign_key_rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["rule_id"] == "foreign_key:FK_CHILD_PARENT"
    )
    assert foreign_key_rule["status"] == "PASSED"
    assert foreign_key_rule["details"]["invalid_reference_count"] == 0
    assert foreign_key_rule["details"]["source_rows_checked"] == 2
    assert foreign_key_rule["details"]["target_keys_available"] == 2


def test_validation_rejects_composite_foreign_key_with_unmatched_tuple(
    tmp_path: Path,
) -> None:
    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_KEY_A", "PARENT_KEY_B"],
        child_reference_fields=["PARENT_REF_A", "PARENT_REF_B"],
        parent_rows=[
            {"PARENT_KEY_A": "1", "PARENT_KEY_B": "10"},
            {"PARENT_KEY_A": "2", "PARENT_KEY_B": "20"},
        ],
        child_rows=[
            {
                "ID": "101",
                "PARENT_REF_A": "1",
                "PARENT_REF_B": "20",
            },
        ],
        child_participation="MANDATORY",
    )

    assert not result.valid
    assert any(
        "references missing PARENT key (1, 20)" in error
        for error in result.errors
    )

    foreign_key_rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["rule_id"] == "foreign_key:FK_CHILD_PARENT"
    )
    assert foreign_key_rule["status"] == "FAILED"
    assert foreign_key_rule["details"]["invalid_reference_count"] == 1


def test_validation_rejects_missing_composite_identity_component(
    tmp_path: Path,
) -> None:
    job_id = "MISSING-COMPOSITE-IDENTITY-COMPONENT"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="ORGANIZATION",
        chunk_number=1,
        rows=[
            {
                "TENANT_ID": "T1",
                "ORGANIZATION_ID": None,
            },
        ],
    )

    specification = {
        "entities": [
            {
                "name": "ORGANIZATION",
                "population": {"count": 1},
                "fields": [
                    {"name": "TENANT_ID", "type": "STRING"},
                    {"name": "ORGANIZATION_ID", "type": "STRING"},
                ],
                "identity": {
                    "fields": ["TENANT_ID", "ORGANIZATION_ID"],
                },
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert not result.valid

    identity_metric = (
        result.evidence.primary_keys["entities"]["ORGANIZATION"]
    )
    assert identity_metric["null_component_count"] == 1

    identity_rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["rule_id"] == "identity:ORGANIZATION"
    )
    assert identity_rule["status"] == "FAILED"
    assert identity_rule["details"]["null_component_count"] == 1


@pytest.mark.parametrize(
    ("score", "expected_status", "expected_valid"),
    [
        ("0", "PASSED", True),
        ("100", "PASSED", True),
        ("-1", "FAILED", False),
        ("101", "FAILED", False),
    ],
    ids=[
        "minimum-boundary",
        "maximum-boundary",
        "below-minimum",
        "above-maximum",
    ],
)
def test_validation_enforces_inclusive_domain_bounds(
    tmp_path: Path,
    score: str,
    expected_status: str,
    expected_valid: bool,
) -> None:
    job_id = "DOMAIN-BOUNDS"

    specification = {
        "entities": [
            {
                "name": "PRODUCT",
                "population": {"count": 1},
                "fields": [
                    {"name": "ID", "type": "INTEGER"},
                    {
                        "name": "SCORE",
                        "type": "INTEGER",
                        "min": 0,
                        "max": 100,
                    },
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
    }

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[{"ID": "1", "SCORE": score}],
    )
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["rule_id"] == "domain:PRODUCT.SCORE"
    )

    assert rule["status"] == expected_status
    assert rule["evaluated"] is (expected_status != "NOT_EVALUATED")
    assert result.valid is expected_valid


def test_validation_marks_invalid_domain_bound_not_evaluated(
    tmp_path: Path,
) -> None:
    job_id = "DOMAIN-INVALID-BOUND"

    specification = {
        "entities": [
            {
                "name": "PRODUCT",
                "population": {"count": 1},
                "fields": [
                    {"name": "ID", "type": "INTEGER"},
                    {
                        "name": "SCORE",
                        "type": "INTEGER",
                        "min": "not-an-integer",
                        "max": 100,
                    },
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
    }

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[{"ID": "1", "SCORE": "50"}],
    )
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["rule_id"] == "domain:PRODUCT.SCORE"
    )

    assert rule["status"] == "NOT_EVALUATED"
    assert rule["evaluated"] is False
    assert rule["details"]["conversion_error_count"] == 1
    assert not result.valid
    assert any("domain rule conversion failed" in error for error in result.errors)


@pytest.mark.parametrize(
    ("field_type", "raw_value", "domain"),
    [
        ("INTEGER", "not-an-integer", {"min": 0, "max": 10}),
        ("DECIMAL", "not-a-decimal", {"min": "0", "max": "10"}),
        ("BOOLEAN", "not-a-boolean", {"allowed_values": [True, False]}),
    ],
    ids=["malformed-integer", "malformed-decimal", "malformed-boolean"],
)
def test_validation_reports_malformed_typed_artifact_values(
    tmp_path: Path,
    field_type: str,
    raw_value: str,
    domain: dict,
) -> None:
    job_id = f"MALFORMED-{field_type}"

    specification = {
        "entities": [
            {
                "name": "PRODUCT",
                "population": {"count": 1},
                "fields": [
                    {"name": "ID", "type": "INTEGER"},
                    {
                        "name": "VALUE",
                        "type": field_type,
                        **domain,
                    },
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
    }

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[{"ID": "1", "VALUE": raw_value}],
    )
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["rule_id"] == "domain:PRODUCT.VALUE"
    )

    assert rule["status"] == "NOT_EVALUATED"
    assert rule["evaluated"] is False

    identity_rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["rule_id"] == "identity:PRODUCT"
    )
    assert identity_rule["status"] == "PASSED"
    assert identity_rule["details"]["conversion_error_count"] == 0

    assert len(result.evidence.conversion_errors) == 1
    conversion_error = result.evidence.conversion_errors[0]
    assert conversion_error["entity"] == "PRODUCT"
    assert conversion_error["row_number"] == 1
    assert conversion_error["field"] == "VALUE"
    assert conversion_error["field_type"] == field_type
    assert conversion_error["raw_value"] == raw_value

    assert not result.valid
    assert any("VALUE" in error for error in result.errors)


@pytest.mark.parametrize(
    ("field_type", "raw_value", "expected_error_type"),
    [
        ("INTEGER", "not-an-integer", "ValueError"),
        ("DECIMAL", "not-a-decimal", "ValueError"),
        ("BOOLEAN", "not-a-boolean", "ValueError"),
    ],
    ids=["integer", "decimal", "boolean"],
)
def test_typed_row_iterator_records_conversion_errors_and_continues(
    tmp_path: Path,
    field_type: str,
    raw_value: str,
    expected_error_type: str,
) -> None:
    job_id = f"ITERATOR-{field_type}"

    specification = {
        "entities": [
            {
                "name": "PRODUCT",
                "population": {"count": 2},
                "fields": [
                    {"name": "ID", "type": "INTEGER"},
                    {"name": "VALUE", "type": field_type},
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
    }

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "VALUE": raw_value},
            {
                "ID": "2",
                "VALUE": "7" if field_type != "BOOLEAN" else "true",
            },
        ],
    )
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    validator = _validator(tmp_path)
    conversion_errors = {}

    rows = list(
        validator._iter_typed_rows(
            data_model_id="TEST-MODEL",
            job_id=job_id,
            entity_name="PRODUCT",
            field_types={
                "ID": "INTEGER",
                "VALUE": field_type,
            },
            conversion_errors=conversion_errors,
        )
    )

    assert len(rows) == 2
    assert rows[0]["ID"] == 1
    assert rows[0]["VALUE"] == raw_value
    assert rows[1]["ID"] == 2

    if field_type == "BOOLEAN":
        assert rows[1]["VALUE"] is True
    else:
        assert rows[1]["VALUE"] == 7

    error = conversion_errors[("PRODUCT", 1, "VALUE")]
    assert error["entity"] == "PRODUCT"
    assert error["row_number"] == 1
    assert error["field"] == "VALUE"
    assert error["field_type"] == field_type
    assert error["raw_value"] == raw_value
    assert error["error_type"] == expected_error_type
    assert error["error"]


def test_validation_marks_constraint_not_evaluated_for_malformed_value(
    tmp_path: Path,
) -> None:
    job_id = "CONSTRAINT-MALFORMED-VALUE"

    specification = {
        "entities": [
            {
                "name": "PRODUCT",
                "population": {"count": 1},
                "fields": [
                    {"name": "ID", "type": "INTEGER"},
                    {"name": "PRICE", "type": "INTEGER"},
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
        "constraints": [
            {
                "entity": "PRODUCT",
                "field": "PRICE",
                "operator": ">",
                "value": 0,
            },
        ],
    }

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[{"ID": "1", "PRICE": "not-an-integer"}],
    )
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["category"] == "CONSTRAINT"
        and rule["details"]["entity"] == "PRODUCT"
        and rule["details"]["field"] == "PRICE"
    )

    assert rule["status"] == "NOT_EVALUATED"
    assert rule["evaluated"] is False
    assert rule["details"]["conversion_error_count"] == 1
    assert len(result.evidence.conversion_errors) == 1
    assert result.evidence.conversion_errors[0]["field"] == "PRICE"
    assert not result.valid


def test_semantic_unique_is_not_evaluated_for_malformed_value(
    tmp_path: Path,
) -> None:
    job_id = "SEM-UNIQUE-MALFORMED"

    specification = _semantic_unique_specification()
    specification["entities"][0]["population"]["count"] = 1
    specification["entities"][0]["fields"][1]["type"] = "INTEGER"

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="PRODUCT",
        chunk_number=1,
        rows=[
            {"ID": "1", "DESCRIPTION": "not-an-integer"},
        ],
    )
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    rule = _semantic_rule(result)

    assert rule["status"] == "NOT_EVALUATED"
    assert rule["evaluated"] is False
    assert rule["details"]["conversion_error_count"] == 1
    assert rule["details"]["evaluation_error"]
    assert len(result.evidence.conversion_errors) == 1
    assert result.evidence.conversion_errors[0]["field"] == "DESCRIPTION"
    assert not result.valid


@pytest.mark.parametrize(
    "malformed_endpoint",
    ["parent", "child"],
    ids=["malformed-parent-key", "malformed-child-key"],
)
def test_malformed_foreign_key_endpoint_is_not_evaluated(
    tmp_path: Path,
    malformed_endpoint: str,
) -> None:
    if malformed_endpoint == "parent":
        parent_rows = [
            {"PARENT_ID": "not-an-integer"},
            {"PARENT_ID": "1"},
        ]
        child_rows = [
            {"ID": "101", "PARENT_REF": "1"},
        ]
    else:
        parent_rows = [
            {"PARENT_ID": "1"},
        ]
        child_rows = [
            {"ID": "101", "PARENT_REF": "not-an-integer"},
        ]

    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_ID"],
        child_reference_fields=["PARENT_REF"],
        parent_rows=parent_rows,
        child_rows=child_rows,
        child_participation="OPTIONAL",
    )

    foreign_key_rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["category"] == "FOREIGN_KEY"
    )
    relationship_rule = next(
        rule
        for rule in result.evidence.rule_results
        if rule["category"] == "RELATIONSHIP_CARDINALITY"
    )

    assert foreign_key_rule["status"] == "NOT_EVALUATED"
    assert foreign_key_rule["evaluated"] is False
    assert foreign_key_rule["details"]["conversion_error_count"] == 1
    assert foreign_key_rule["details"]["invalid_reference_count"] == 0

    assert relationship_rule["status"] == "NOT_EVALUATED"
    assert relationship_rule["evaluated"] is False
    assert relationship_rule["details"]["conversion_error_count"] == 1
    assert relationship_rule["details"]["dangling_reference_count"] == 0

    assert len(result.evidence.conversion_errors) == 1
    assert not result.valid


def test_validation_detects_duplicate_composite_identity(
    tmp_path: Path,
) -> None:
    job_id = "DUPLICATE-COMPOSITE-IDENTITY"

    rows = [
        {"TENANT_ID": "T1", "ORGANIZATION_ID": "O1"},
        {"TENANT_ID": "T1", "ORGANIZATION_ID": "O2"},
        {"TENANT_ID": "T2", "ORGANIZATION_ID": "O1"},
        {"TENANT_ID": "T1", "ORGANIZATION_ID": "O1"},
    ]

    _write_chunk(
        root=tmp_path,
        job_id=job_id,
        entity_name="ORGANIZATION",
        chunk_number=1,
        rows=rows,
    )

    specification = {
        "entities": [
            {
                "name": "ORGANIZATION",
                "population": {"count": 4},
                "fields": [
                    {"name": "TENANT_ID", "type": "STRING"},
                    {"name": "ORGANIZATION_ID", "type": "STRING"},
                ],
                "identity": {
                    "fields": ["TENANT_ID", "ORGANIZATION_ID"],
                },
            },
        ],
    }

    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert not result.valid

    duplicate_errors = [
        error for error in result.errors
        if "duplicate identity" in error
    ]

    assert len(duplicate_errors) == 1
    assert "('T1', 'O1')" in duplicate_errors[0]


def _relationship_rule(result):
    return next(
        rule
        for rule in result.evidence.rule_results
        if rule["category"] == "RELATIONSHIP_CARDINALITY"
    )


@pytest.mark.parametrize(
    "reverse_relationship",
    [False, True],
    ids=["forward-fk-direction", "reverse-fk-direction"],
)
def test_validation_rejects_parent_without_child_for_mandatory_parent_participation(
    tmp_path: Path,
    reverse_relationship: bool,
) -> None:
    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_ID"],
        child_reference_fields=["PARENT_REF"],
        parent_rows=[
            {"PARENT_ID": "1"},
            {"PARENT_ID": "2"},
        ],
        child_rows=[
            {"ID": "101", "PARENT_REF": "1"},
        ],
        child_participation="OPTIONAL",
        source_participation=(
            "MANDATORY" if reverse_relationship else "OPTIONAL"
        ),
        target_participation="MANDATORY",
        reverse_relationship=reverse_relationship,
        relationship_type=(
            "ONE_TO_MANY" if reverse_relationship else "MANY_TO_ONE"
        ),
    )

    rule = _relationship_rule(result)

    assert not result.valid
    assert rule["status"] == "FAILED"
    assert rule["details"]["parents_without_children"] == 1
    assert any(
        "Mandatory parent-side participation" in reason
        for reason in rule["details"]["reasons"]
    )
    assert any(
        "Mandatory parent-side participation" in error
        for error in result.errors
    )



def test_validation_enforces_updated_mandatory_parent_participation(
    tmp_path: Path,
) -> None:
    # Begin with an optional relationship.
    updated_relationship = {
        "source": {"entity": "CHILD", "fields": ["PARENT_REF"]},
        "target": {"entity": "PARENT", "fields": ["PARENT_ID"]},
        "type": "MANY_TO_ONE",
        "source_participation": "OPTIONAL",
        "target_participation": "OPTIONAL",
    }

    # Simulate the persisted participation edit.
    updated_relationship["target_participation"] = "MANDATORY"

    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_ID"],
        child_reference_fields=["PARENT_REF"],
        parent_rows=[
            {"PARENT_ID": "1"},
            {"PARENT_ID": "2"},
        ],
        child_rows=[
            {"ID": "101", "PARENT_REF": "1"},
        ],
        child_participation="OPTIONAL",
        target_participation=updated_relationship["target_participation"],
        relationship_type=updated_relationship["type"],
    )

    rule = _relationship_rule(result)

    assert not result.valid
    assert rule["status"] == "FAILED"
    assert rule["details"]["parents_without_children"] == 1
    assert any(
        "Mandatory parent-side participation" in reason
        for reason in rule["details"]["reasons"]
    )


def test_validation_accepts_unreferenced_parent_with_optional_parent_participation(
    tmp_path: Path,
) -> None:
    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_ID"],
        child_reference_fields=["PARENT_REF"],
        parent_rows=[
            {"PARENT_ID": "1"},
            {"PARENT_ID": "2"},
        ],
        child_rows=[
            {"ID": "101", "PARENT_REF": "1"},
        ],
        child_participation="OPTIONAL",
        target_participation="OPTIONAL",
    )

    rule = _relationship_rule(result)

    assert result.valid
    assert rule["status"] == "PASSED"
    assert rule["details"]["parents_without_children"] == 1
    assert rule["details"]["dangling_reference_count"] == 0


def test_validation_rejects_duplicate_child_references_for_one_to_one_relationship(
    tmp_path: Path,
) -> None:
    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_ID"],
        child_reference_fields=["PARENT_REF"],
        parent_rows=[
            {"PARENT_ID": "1"},
            {"PARENT_ID": "2"},
        ],
        child_rows=[
            {"ID": "101", "PARENT_REF": "1"},
            {"ID": "102", "PARENT_REF": "1"},
        ],
        child_participation="OPTIONAL",
        relationship_type="ONE_TO_ONE",
    )

    rule = _relationship_rule(result)

    assert not result.valid
    assert rule["status"] == "FAILED"
    assert rule["details"]["duplicate_child_reference_rows"] == 1
    assert any(
        "ONE_TO_ONE cardinality is violated" in reason
        for reason in rule["details"]["reasons"]
    )


def test_validation_rejects_dangling_child_reference(
    tmp_path: Path,
) -> None:
    result = _run_foreign_key_nullability_case(
        tmp_path=tmp_path,
        parent_fields=["PARENT_ID"],
        child_reference_fields=["PARENT_REF"],
        parent_rows=[
            {"PARENT_ID": "1"},
        ],
        child_rows=[
            {"ID": "101", "PARENT_REF": "999"},
        ],
        child_participation="OPTIONAL",
    )

    rule = _relationship_rule(result)

    assert not result.valid
    assert rule["status"] == "FAILED"
    assert rule["details"]["dangling_reference_count"] == 1
    assert any(
        "child references do not match a parent endpoint" in reason
        for reason in rule["details"]["reasons"]
    )


def test_validation_marks_zero_row_rules_not_evaluated(
    tmp_path: Path,
) -> None:
    job_id = "ZERO-ROW-NOT-EVALUATED"

    specification = {
        "entities": [
            {
                "name": "PRODUCT",
                "population": {"count": 0},
                "fields": [
                    {"name": "ID", "type": "INTEGER"},
                    {
                        "name": "SCORE",
                        "type": "INTEGER",
                        "min": 0,
                        "max": 100,
                    },
                ],
                "identity": {"fields": ["ID"]},
            },
        ],
    }

    # No chunk files are created. The committed manifest therefore
    # represents a valid zero-row generation artifact.
    _commit_chunks(
        root=tmp_path,
        job_id=job_id,
        specification=specification,
    )

    result = _validator(tmp_path).validate(
        specification=specification,
        data_model_id="TEST-MODEL",
        job_id=job_id,
    )

    assert result.expected_rows == 0
    assert result.generated_rows == 0

    rules = {
        rule["rule_id"]: rule
        for rule in result.evidence.rule_results
    }

    for rule_id in (
        "schema:PRODUCT",
        "identity:PRODUCT",
        "domain:PRODUCT.SCORE",
    ):
        assert rules[rule_id]["status"] == "NOT_EVALUATED"
        assert rules[rule_id]["evaluated"] is False

    population_rule = rules["population:PRODUCT"]
    assert population_rule["status"] == "PASSED"
    assert population_rule["details"]["complete"] is True
    assert population_rule["details"]["generated_rows"] == 0

    coverage = result.evidence.coverage
    assert coverage["conformance_status"] == "INCOMPLETE"
    assert coverage["conformance_rules_failed"] == 0
    assert coverage["conformance_rules_not_evaluated"] == 3


def test_validation_reports_all_stages_and_ignores_callback_errors():
    events = []
    validator = GenerationValidator(artifact_reader=MagicMock())

    result = validator.validate(
        specification={"entities": [], "foreign_keys": []},
        data_model_id="TEST-MODEL",
        job_id="progress-test",
        progress_callback=lambda **event: events.append(event),
    )

    expected_stages = [
        "population_counts",
        "identity_uniqueness",
        "constraint_validation",
        "schema_evidence",
        "domain_validity",
        "null_completeness",
        "foreign_key_integrity",
        "validation_coverage",
        "semantic_unique",
        "rule_level_conformance",
    ]

    assert result is not None
    assert [event["stage"] for event in events] == expected_stages
    assert events[0]["status"] == "STARTED"
    assert all(event["status"] == "PROGRESS" for event in events[1:])

    def failing_callback(**event):
        raise RuntimeError("Progress sink unavailable")

    # Callback failure must not change the validation outcome.
    second_result = validator.validate(
        specification={"entities": [], "foreign_keys": []},
        data_model_id="TEST-MODEL",
        job_id="progress-test",
        progress_callback=failing_callback,
    )
    assert second_result.valid == result.valid
